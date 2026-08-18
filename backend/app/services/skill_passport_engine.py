"""
Skill Passport engine — Career Intelligence module.

Deterministic by design (see project spec / skill_graph_engine.py's own
docstring for the same philosophy): every score, level, status, gap, and
recommendation below is plain arithmetic over real rows already in the
database. No LLM is ever called here, and no LLM output can change a score.

WHAT THIS MODULE DOES NOT DO
  - It does not introduce a second skill taxonomy. Every skill in the
    passport is a leaf SkillNode from the student's selected CareerTrack —
    the exact same graph used by Skill Graph / Skill Gap / Next Best Action
    (see skill_graph_engine.py) and by the JD/GitHub analyzers.
  - It does not duplicate full records from other features. Evidence is
    read live from ChallengeAttempt / InterviewAnswer / Resume (already
    persisted elsewhere) or from the two small receipt tables
    (GithubSkillSignal, JDGapSignal) that exist only because GitHub/JD
    analysis are deliberately "compute fresh, don't store" services.

EVIDENCE MODEL
  Four evidence source types feed a skill's score, each with a different
  reliability weight (documented in SOURCE_WEIGHT below):
    - challenge  (1.00) objective: a graded 15-min challenge attempt
    - interview  (0.90) objective: a graded mock-interview answer whose
                 question/key-points mention this skill by name
    - github     (0.70) self-reported but code-derived: this skill was
                 detected in a repo the student pointed the analyzer at
    - resume     (0.40) purely self-reported: the skill is listed in a
                 resume project's tech stack or the student's profile

  Within a single source, at most the 5 MOST RECENT pieces of evidence
  count, and each additional one counts for less (RANK_DECAY) — this is
  the "cap repeated evidence" / "avoid keyword-spam" requirement: spamming
  ten challenge attempts cannot out-vote one strong, diverse evidence set.
  Older evidence is also discounted (RECENCY_FACTOR) so a skill assessed a
  year ago and never touched since doesn't look as fresh as one assessed
  last week.

SCORE
  score = weighted average of evidence strengths, weight = source_weight *
  rank_decay * recency_factor for each kept evidence item. 0-100, deterministic,
  and every input is visible in the returned "explanation" breakdown.

STATUS (priority order, first match wins)
  missing            no evidence of any kind
  verified           has objective evidence (challenge/interview) AND score >= 70
  supported          has objective evidence AND score >= 40
  inferred           only self-reported evidence (resume/github), any score
  needs_improvement  has objective evidence but score < 40

PROFICIENCY LEVEL (from score)
  < 20 beginner | < 40 developing | < 65 intermediate | < 85 advanced | else expert
"""
import re
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import (
    ChallengeAttempt,
    ChallengeStatus,
    EvidenceSourceType,
    GithubSkillSignal,
    InterviewAnswer,
    InterviewAttempt,
    InterviewAttemptStatus,
    InterviewQuestion,
    JDGapSignal,
    ProficiencyLevel,
    Resume,
    SkillAssessmentHistory,
    SkillAssessmentSnapshot,
    SkillEvidenceStatus,
    SkillNode,
    StudentProfile,
)

FORMULA_VERSION = "v1"

# Reliability weight per evidence source — how much a single piece of
# evidence from that source is trusted relative to the others.
SOURCE_WEIGHT: Dict[str, float] = {
    EvidenceSourceType.challenge.value: 1.00,
    EvidenceSourceType.interview.value: 0.90,
    EvidenceSourceType.github.value: 0.70,
    EvidenceSourceType.resume.value: 0.40,
}

# At most this many evidence items per source are ever counted, most
# recent first, with diminishing weight per rank — the anti keyword-spam /
# anti-dominance cap.
MAX_EVIDENCE_PER_SOURCE = 5
RANK_DECAY = [1.0, 0.7, 0.5, 0.3, 0.15]

# Fixed base "strength" (0-100) for evidence types that aren't already a
# graded percentage.
GITHUB_EVIDENCE_STRENGTH = 60.0
RESUME_EVIDENCE_STRENGTH = 45.0

VERIFIED_SCORE_THRESHOLD = 70.0
SUPPORTED_SCORE_THRESHOLD = 40.0
NEEDS_IMPROVEMENT_THRESHOLD = 40.0

LEVEL_THRESHOLDS = [
    (20.0, ProficiencyLevel.beginner),
    (40.0, ProficiencyLevel.developing),
    (65.0, ProficiencyLevel.intermediate),
    (85.0, ProficiencyLevel.advanced),
]

INSUFFICIENT_EVIDENCE_COUNT = 2
STALE_EVIDENCE_DAYS = 120

# History is only appended when the score moves by at least this much (or
# the status changes, or it's the very first assessment) — keeps the
# progress-over-time table meaningful instead of one row per no-op recalc.
HISTORY_SCORE_DELTA = 0.5


def _recency_factor(occurred_at: Optional[datetime]) -> float:
    if occurred_at is None:
        return 0.4
    days = max(0, (datetime.utcnow() - occurred_at).days)
    if days <= 30:
        return 1.0
    if days <= 90:
        return 0.85
    if days <= 180:
        return 0.65
    return 0.4


def _level_for(score: float) -> ProficiencyLevel:
    for ceiling, level in LEVEL_THRESHOLDS:
        if score < ceiling:
            return level
    return ProficiencyLevel.expert


def _word_boundary(term: str, text_lower: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])", text_lower) is not None


# ---------------------------------------------------------------------------
# Evidence gathering — one function per source, each returns a flat list of
# {strength, occurred_at, detail, ref_id} dicts for a single skill node.
# ---------------------------------------------------------------------------
def _challenge_evidence(db: Session, student_id: str, node: SkillNode) -> List[dict]:
    attempts = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.student_id == student_id,
            ChallengeAttempt.node_id == node.id,
            ChallengeAttempt.status == ChallengeStatus.completed,
        )
        .order_by(ChallengeAttempt.completed_at.desc())
        .all()
    )
    out = []
    for a in attempts:
        total = len(a.question_ids) or 10
        strength = round((a.correct_count / total) * 100, 1)
        out.append(
            {
                "strength": strength,
                "occurred_at": a.completed_at or a.started_at,
                "detail": f"Challenge attempt: {a.correct_count}/{total} correct ({strength:.0f}%).",
                "ref_id": a.id,
            }
        )
    return out


def _interview_evidence(db: Session, student_id: str, node: SkillNode) -> List[dict]:
    """A mock-interview answer counts as evidence for a skill if the
    question text or one of its key_points mentions the skill's name
    (same deterministic word-boundary technique jd_analyzer.py uses to
    scope a JD to the skill graph — no LLM, no fuzzy guessing)."""
    name_lower = node.name.lower()
    rows = (
        db.query(InterviewAnswer, InterviewAttempt, InterviewQuestion)
        .join(InterviewAttempt, InterviewAnswer.attempt_id == InterviewAttempt.id)
        .join(InterviewQuestion, InterviewAnswer.question_id == InterviewQuestion.id)
        .filter(
            InterviewAttempt.student_id == student_id,
            InterviewAttempt.status == InterviewAttemptStatus.completed,
        )
        .order_by(InterviewAnswer.answered_at.desc())
        .all()
    )
    out = []
    for answer, attempt, question in rows:
        text_lower = question.question_text.lower()
        key_points_lower = " ".join(question.key_points or []).lower()
        if _word_boundary(name_lower, text_lower) or _word_boundary(name_lower, key_points_lower):
            out.append(
                {
                    "strength": round(answer.score_pct, 1),
                    "occurred_at": answer.answered_at,
                    "detail": f"Mock interview answer touching {node.name} scored {answer.score_pct:.0f}%.",
                    "ref_id": answer.id,
                }
            )
    return out


def _github_evidence(db: Session, student_id: str, node: SkillNode) -> List[dict]:
    rows = (
        db.query(GithubSkillSignal)
        .filter(GithubSkillSignal.student_id == student_id, GithubSkillSignal.node_id == node.id)
        .order_by(GithubSkillSignal.detected_at.desc())
        .all()
    )
    return [
        {
            "strength": GITHUB_EVIDENCE_STRENGTH,
            "occurred_at": r.detected_at,
            "detail": f"{r.repo_full_name}: {r.detail}",
            "ref_id": r.repo_full_name,
        }
        for r in rows
    ]


def _resume_evidence(db: Session, student_id: str, node: SkillNode) -> List[dict]:
    """Live-read, not persisted — Resume already IS the persisted record;
    a passport row would just be a stale copy of it. At most one evidence
    item per resume (claiming the same skill in five bullet points isn't
    five pieces of evidence)."""
    name_lower = node.name.lower()
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    if profile and profile.skills:
        if any(name_lower == s.strip().lower() for s in profile.skills):
            return [
                {
                    "strength": RESUME_EVIDENCE_STRENGTH,
                    "occurred_at": profile.updated_at,
                    "detail": "Listed in student profile skills.",
                    "ref_id": "profile",
                }
            ]
    resume = db.query(Resume).filter(Resume.student_id == student_id).first()
    if resume:
        for project in resume.projects:
            if any(name_lower == t.strip().lower() for t in (project.tech_stack or [])):
                return [
                    {
                        "strength": RESUME_EVIDENCE_STRENGTH,
                        "occurred_at": resume.updated_at,
                        "detail": f"Listed in resume project '{project.title}'.",
                        "ref_id": project.id,
                    }
                ]
    return []


def gather_evidence(db: Session, student_id: str, node: SkillNode) -> Dict[str, List[dict]]:
    return {
        EvidenceSourceType.challenge.value: _challenge_evidence(db, student_id, node),
        EvidenceSourceType.interview.value: _interview_evidence(db, student_id, node),
        EvidenceSourceType.github.value: _github_evidence(db, student_id, node),
        EvidenceSourceType.resume.value: _resume_evidence(db, student_id, node),
    }


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def score_skill(evidence_by_source: Dict[str, List[dict]]) -> dict:
    """Pure function: evidence in, (score, confidence, status, level,
    evidence_count, explanation) out. No DB access — trivially testable
    and trivially deterministic."""
    contributions = []
    total_evidence_count = 0
    objective_evidence_count = 0
    latest_occurred_at: Optional[datetime] = None

    for source, items in evidence_by_source.items():
        # Cap: most recent MAX_EVIDENCE_PER_SOURCE items only, ranked by
        # recency so the freshest evidence always counts fully first.
        items_sorted = sorted(items, key=lambda i: i["occurred_at"] or datetime.min, reverse=True)
        kept = items_sorted[:MAX_EVIDENCE_PER_SOURCE]
        for rank, item in enumerate(kept):
            recency = _recency_factor(item["occurred_at"])
            weight = SOURCE_WEIGHT[source] * RANK_DECAY[rank] * recency
            contributions.append(
                {
                    "source": source,
                    "strength": item["strength"],
                    "weight": round(weight, 4),
                    "detail": item["detail"],
                    "occurred_at": item["occurred_at"].isoformat() if item["occurred_at"] else None,
                }
            )
            total_evidence_count += 1
            if source in (EvidenceSourceType.challenge.value, EvidenceSourceType.interview.value):
                objective_evidence_count += 1
            if item["occurred_at"] and (latest_occurred_at is None or item["occurred_at"] > latest_occurred_at):
                latest_occurred_at = item["occurred_at"]

    weight_sum = sum(c["weight"] for c in contributions)
    if weight_sum <= 0:
        score = 0.0
    else:
        score = sum(c["strength"] * c["weight"] for c in contributions) / weight_sum
    score = round(min(100.0, max(0.0, score)), 1)

    distinct_sources = len({c["source"] for c in contributions})
    confidence = round(min(100.0, distinct_sources * 15.0 + min(total_evidence_count, 6) * 10.0), 1)

    if total_evidence_count == 0:
        status = SkillEvidenceStatus.missing
    elif objective_evidence_count > 0 and score >= VERIFIED_SCORE_THRESHOLD:
        status = SkillEvidenceStatus.verified
    elif objective_evidence_count > 0 and score >= SUPPORTED_SCORE_THRESHOLD:
        status = SkillEvidenceStatus.supported
    elif objective_evidence_count == 0:
        status = SkillEvidenceStatus.inferred
    else:
        status = SkillEvidenceStatus.needs_improvement

    level = _level_for(score) if total_evidence_count > 0 else ProficiencyLevel.beginner

    return {
        "score": score,
        "confidence": confidence,
        "status": status,
        "level": level,
        "evidence_count": total_evidence_count,
        "latest_evidence_at": latest_occurred_at,
        "explanation": {
            "contributions": sorted(contributions, key=lambda c: -c["weight"]),
            "objective_evidence_count": objective_evidence_count,
            "distinct_sources": distinct_sources,
        },
    }


# ---------------------------------------------------------------------------
# Track / node resolution (mirrors skill_graph_engine.py's pattern)
# ---------------------------------------------------------------------------
def _leaf_nodes_for_track(db: Session, track_id: str) -> List[SkillNode]:
    nodes = db.query(SkillNode).filter(SkillNode.track_id == track_id).all()
    children = defaultdict(list)
    for n in nodes:
        children[n.parent_id].append(n)
    return [n for n in nodes if not children[n.id] and not n.is_role]


def _resolve_track_id(db: Session, student_id: str) -> Optional[str]:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    return profile.career_goal_track_id if profile else None


# ---------------------------------------------------------------------------
# Recalculation — the only function that writes to the DB.
# ---------------------------------------------------------------------------
def recalculate(db: Session, student_id: str) -> List[SkillAssessmentSnapshot]:
    """Deterministic + idempotent: calling this twice in a row with no new
    evidence in between produces byte-identical snapshot rows (only
    calculated_at's timestamp moves — the score, level, status, confidence,
    and explanation do not)."""
    track_id = _resolve_track_id(db, student_id)
    if not track_id:
        return []

    nodes = _leaf_nodes_for_track(db, track_id)
    existing = {
        s.node_id: s
        for s in db.query(SkillAssessmentSnapshot).filter(SkillAssessmentSnapshot.student_id == student_id).all()
    }

    snapshots = []
    for node in nodes:
        evidence = gather_evidence(db, student_id, node)
        result = score_skill(evidence)

        row = existing.get(node.id)
        is_new = row is None
        if is_new:
            row = SkillAssessmentSnapshot(student_id=student_id, node_id=node.id)
            db.add(row)

        score_changed = is_new or abs((row.score or 0.0) - result["score"]) >= HISTORY_SCORE_DELTA
        status_changed = is_new or row.status != result["status"]

        row.score = result["score"]
        row.proficiency_level = result["level"]
        row.confidence = result["confidence"]
        row.status = result["status"]
        row.evidence_count = result["evidence_count"]
        row.formula_version = FORMULA_VERSION
        row.calculated_at = datetime.utcnow()
        row.explanation = result["explanation"]

        if score_changed or status_changed:
            db.add(
                SkillAssessmentHistory(
                    student_id=student_id,
                    node_id=node.id,
                    score=result["score"],
                    proficiency_level=result["level"],
                    status=result["status"],
                    formula_version=FORMULA_VERSION,
                )
            )
        snapshots.append(row)

    db.commit()
    for s in snapshots:
        db.refresh(s)
    return snapshots


def get_or_build_snapshots(db: Session, student_id: str) -> List[SkillAssessmentSnapshot]:
    """Read path for GET endpoints: recalculates only when the student has
    a track selected but no snapshots yet (first view), otherwise serves
    what's already persisted so a page load never has "recalculate"
    side-effects the student didn't ask for. Use recalculate() directly for
    the explicit refresh action."""
    track_id = _resolve_track_id(db, student_id)
    if not track_id:
        return []
    has_any = (
        db.query(SkillAssessmentSnapshot)
        .join(SkillNode, SkillAssessmentSnapshot.node_id == SkillNode.id)
        .filter(SkillAssessmentSnapshot.student_id == student_id, SkillNode.track_id == track_id)
        .first()
    )
    if not has_any:
        return recalculate(db, student_id)
    return (
        db.query(SkillAssessmentSnapshot)
        .join(SkillNode, SkillAssessmentSnapshot.node_id == SkillNode.id)
        .filter(SkillAssessmentSnapshot.student_id == student_id, SkillNode.track_id == track_id)
        .all()
    )


# ---------------------------------------------------------------------------
# Gap identification + recommendations
# ---------------------------------------------------------------------------
def recommendation_for(node: SkillNode, snap: SkillAssessmentSnapshot, latest_evidence_at: Optional[datetime]) -> str:
    if snap.status == SkillEvidenceStatus.missing:
        return (
            f"Start building evidence for {node.name} — try a 15-min challenge on it, "
            f"then a mock interview question that covers it."
        )
    if snap.evidence_count < INSUFFICIENT_EVIDENCE_COUNT:
        return (
            f"Build more evidence for {node.name} — only {snap.evidence_count} evidence "
            f"point{'s' if snap.evidence_count != 1 else ''} so far. Try another 15-min challenge or a mock interview answer covering it."
        )
    if snap.status == SkillEvidenceStatus.inferred:
        return (
            f"{node.name} is only claimed in your resume/profile so far — complete a 15-min "
            f"challenge on it to turn this into verified evidence."
        )
    if snap.status == SkillEvidenceStatus.needs_improvement or snap.score < node.required_level:
        gap_to_go = max(0.0, node.required_level - snap.score)
        challenges_needed = max(1, int(gap_to_go // 15) + 1)
        return (
            f"Improve {node.name} by completing {challenges_needed} more challenge"
            f"{'s' if challenges_needed != 1 else ''} and scoring above {node.required_level:.0f}%."
        )
    if latest_evidence_at and (datetime.utcnow() - latest_evidence_at).days > STALE_EVIDENCE_DAYS:
        days = (datetime.utcnow() - latest_evidence_at).days
        return f"Your {node.name} evidence is {days} days old — refresh it with a new challenge attempt or interview answer."
    return f"Keep {node.name} sharp with periodic practice — it's currently in good shape."


def skill_gaps(db: Session, student_id: str) -> dict:
    track_id = _resolve_track_id(db, student_id)
    if not track_id:
        return {
            "weak_skills": [],
            "missing_skills": [],
            "insufficient_evidence_skills": [],
            "stale_evidence_skills": [],
            "high_value_missing_from_jd": [],
            "recommendations": [],
        }

    snapshots = get_or_build_snapshots(db, student_id)
    node_by_id = {n.id: n for n in _leaf_nodes_for_track(db, track_id)}
    snap_by_node = {s.node_id: s for s in snapshots}

    weak, missing, insufficient, stale = [], [], [], []
    recommendations = []

    for node_id, node in node_by_id.items():
        snap = snap_by_node.get(node_id)
        if snap is None:
            continue
        latest_evidence_at = None
        contribs = (snap.explanation or {}).get("contributions") or []
        if contribs:
            latest_evidence_at = max(
                (datetime.fromisoformat(c["occurred_at"]) for c in contribs if c.get("occurred_at")),
                default=None,
            )

        entry = {
            "node_id": node.id,
            "name": node.name,
            "category": node.category,
            "score": snap.score,
            "required_level": node.required_level,
            "status": snap.status.value if hasattr(snap.status, "value") else snap.status,
            "evidence_count": snap.evidence_count,
        }

        if snap.status == SkillEvidenceStatus.missing:
            missing.append(entry)
        elif snap.status == SkillEvidenceStatus.needs_improvement or snap.score < node.required_level:
            weak.append(entry)

        if snap.evidence_count < INSUFFICIENT_EVIDENCE_COUNT:
            insufficient.append(entry)

        if latest_evidence_at and (datetime.utcnow() - latest_evidence_at).days > STALE_EVIDENCE_DAYS:
            stale.append({**entry, "days_since_evidence": (datetime.utcnow() - latest_evidence_at).days})

        if snap.status in (SkillEvidenceStatus.missing, SkillEvidenceStatus.needs_improvement, SkillEvidenceStatus.inferred) or (
            snap.evidence_count < INSUFFICIENT_EVIDENCE_COUNT
        ):
            recommendations.append({"node_id": node.id, "name": node.name, "text": recommendation_for(node, snap, latest_evidence_at)})

    jd_rows = (
        db.query(JDGapSignal)
        .filter(JDGapSignal.student_id == student_id)
        .order_by(JDGapSignal.required_level.desc())
        .all()
    )
    high_value_missing = [
        {
            "node_id": r.node_id,
            "name": r.node_name,
            "status_at_analysis": r.status_at_analysis,
            "required_level": r.required_level,
            "analyzed_at": r.analyzed_at,
        }
        for r in jd_rows
        # Only surface it if the node is still in this track AND the
        # student hasn't already verified it since that JD was analyzed —
        # otherwise a stale gap signal would keep recommending something
        # the student has since demonstrably learned.
        if r.node_id in node_by_id and snap_by_node.get(r.node_id) and snap_by_node[r.node_id].status != SkillEvidenceStatus.verified
    ]

    weak.sort(key=lambda e: -(e["required_level"] - e["score"]))
    missing.sort(key=lambda e: -e["required_level"])
    recommendations.sort(key=lambda r: r["node_id"])

    return {
        "weak_skills": weak,
        "missing_skills": missing,
        "insufficient_evidence_skills": insufficient,
        "stale_evidence_skills": stale,
        "high_value_missing_from_jd": high_value_missing,
        "recommendations": recommendations,
    }


# ---------------------------------------------------------------------------
# Overview + evidence timeline (read helpers for the router)
# ---------------------------------------------------------------------------
def passport_overview(db: Session, student_id: str, snapshots: List[SkillAssessmentSnapshot]) -> dict:
    if not snapshots:
        return {
            "has_track": _resolve_track_id(db, student_id) is not None,
            "overall_score": 0.0,
            "strong_skills_count": 0,
            "needs_improvement_count": 0,
            "evidence_backed_count": 0,
            "recently_improved_count": 0,
            "total_skills": 0,
        }
    overall = round(sum(s.score for s in snapshots) / len(snapshots), 1)
    strong = sum(1 for s in snapshots if s.status == SkillEvidenceStatus.verified)
    needs_improvement = sum(
        1 for s in snapshots if s.status in (SkillEvidenceStatus.needs_improvement, SkillEvidenceStatus.missing)
    )
    evidence_backed = sum(1 for s in snapshots if s.evidence_count > 0)

    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_history_nodes = {
        h.node_id
        for h in db.query(SkillAssessmentHistory)
        .filter(SkillAssessmentHistory.student_id == student_id, SkillAssessmentHistory.recorded_at >= week_ago)
        .all()
    }

    return {
        "has_track": True,
        "overall_score": overall,
        "strong_skills_count": strong,
        "needs_improvement_count": needs_improvement,
        "evidence_backed_count": evidence_backed,
        "recently_improved_count": len(recent_history_nodes),
        "total_skills": len(snapshots),
    }


def evidence_timeline(db: Session, student_id: str, node_id: Optional[str] = None, limit: int = 30) -> List[dict]:
    q = db.query(SkillAssessmentSnapshot).filter(SkillAssessmentSnapshot.student_id == student_id)
    if node_id:
        q = q.filter(SkillAssessmentSnapshot.node_id == node_id)
    snapshots = q.all()

    events = []
    for snap in snapshots:
        node = db.query(SkillNode).filter(SkillNode.id == snap.node_id).first()
        if not node:
            continue
        for c in (snap.explanation or {}).get("contributions", []):
            if c.get("occurred_at"):
                events.append(
                    {
                        "node_id": node.id,
                        "skill_name": node.name,
                        "source": c["source"],
                        "detail": c["detail"],
                        "occurred_at": c["occurred_at"],
                    }
                )
    events.sort(key=lambda e: e["occurred_at"], reverse=True)
    return events[:limit]


def score_history(db: Session, student_id: str, node_id: str) -> List[dict]:
    rows = (
        db.query(SkillAssessmentHistory)
        .filter(SkillAssessmentHistory.student_id == student_id, SkillAssessmentHistory.node_id == node_id)
        .order_by(SkillAssessmentHistory.recorded_at.asc())
        .all()
    )
    return [{"score": r.score, "status": r.status.value, "recorded_at": r.recorded_at} for r in rows]
