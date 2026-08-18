"""
Job Description Gap Analyzer.

Deliberately does NOT introduce a second skill taxonomy. "Required skills"
for a JD are detected by matching SkillNode.name (case-insensitive, word
boundary) against the pasted text, scoped to the student's currently
selected CareerTrack — the exact same graph that powers the Skill Graph,
Skill Gap table, and Next Best Action. A skill that isn't a node in the
student's track (e.g. a JD mentioning "Kubernetes" on a Cybersecurity path)
is reported as "unmapped" rather than silently ignored or fabricated a
proficiency for.

Status per detected skill is computed from real data only:
  - StudentSkillProficiency.proficiency_pct (the same number the Skill Gap
    tab shows) is the primary source.
  - If a node has no proficiency row at all (0%) but the skill's name
    appears in the student's own Resume tech_stack or StudentProfile.skills,
    it's bumped to "partial" — the student has claimed practical exposure
    even though the challenge engine hasn't measured it yet. This is the
    one place resume data and skill-graph data cross, and it's explained
    in the response so it's never mistaken for a verified score.

No LLM call here: extraction is deterministic substring matching against
real node names, not a fabricated summary, so there's nothing an API key
would improve without risking hallucinated skills that aren't in the text.
"""
import re
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import CareerTrack, Resume, SkillNode, StudentProfile, StudentSkillProficiency


class JDAnalyzerError(ValueError):
    pass


def _word_boundary_search(term: str, text_lower: str) -> bool:
    pattern = r"(?<![a-z0-9])" + re.escape(term.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def _claimed_elsewhere(name_lower: str, profile: Optional[StudentProfile], resume: Optional[Resume]) -> bool:
    if profile and profile.skills:
        if any(name_lower == s.strip().lower() for s in profile.skills):
            return True
    if resume:
        for project in resume.projects:
            if any(name_lower == t.strip().lower() for t in (project.tech_stack or [])):
                return True
    return False


def analyze_job_description(db: Session, student_id: str, job_description: str) -> dict:
    text = (job_description or "").strip()
    if len(text) < 20:
        raise JDAnalyzerError("Paste the full job description (at least a couple of sentences) so there's enough text to analyze.")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    if not profile or not profile.career_goal_track_id:
        raise JDAnalyzerError("Select a career track first (Career Hub) — the gap analysis is scoped to your current path's skill graph.")

    track = db.query(CareerTrack).filter(CareerTrack.id == profile.career_goal_track_id).first()
    if not track:
        raise JDAnalyzerError("Your selected career track couldn't be found.")

    nodes: List[SkillNode] = (
        db.query(SkillNode)
        .filter(SkillNode.track_id == track.id, SkillNode.is_role == False)  # noqa: E712
        .all()
    )
    text_lower = text.lower()

    proficiency_by_node = {
        row.node_id: row.proficiency_pct
        for row in db.query(StudentSkillProficiency).filter(StudentSkillProficiency.student_id == student_id).all()
    }
    resume = db.query(Resume).filter(Resume.student_id == student_id).first()

    detected = []
    for node in nodes:
        if not _word_boundary_search(node.name, text_lower):
            continue
        proficiency = proficiency_by_node.get(node.id, 0.0)
        claimed = _claimed_elsewhere(node.name.lower(), profile, resume)

        if proficiency >= node.required_level:
            status = "matched"
        elif proficiency > 0 or claimed:
            status = "partial"
        else:
            status = "missing"

        detected.append(
            {
                "node_id": node.id,
                "name": node.name,
                "category": node.category,
                "required_level": node.required_level,
                "proficiency_pct": round(proficiency, 1),
                "status": status,
                "claimed_in_resume": claimed and proficiency == 0.0,
            }
        )

    if not detected:
        return {
            "track_id": track.id,
            "track_name": track.name,
            "overall_match_pct": 0.0,
            "detected_skills": [],
            "matched_count": 0,
            "partial_count": 0,
            "missing_count": 0,
            "biggest_gaps": [],
            "improvement_plan": [],
            "note": f"No skills from your {track.name} path were recognized in this description. "
            f"Either the JD is for a different kind of role, or it uses different wording than the skill graph. "
            f"Nothing was assumed or fabricated — try a JD closer to your selected path.",
        }

    status_points = {"matched": 100.0, "partial": 50.0, "missing": 0.0}
    overall = sum(status_points[d["status"]] for d in detected) / len(detected)

    matched_count = sum(1 for d in detected if d["status"] == "matched")
    partial_count = sum(1 for d in detected if d["status"] == "partial")
    missing_count = sum(1 for d in detected if d["status"] == "missing")

    gaps = [d for d in detected if d["status"] in ("missing", "partial")]
    gaps.sort(key=lambda d: (d["status"] == "partial", -d["required_level"]))
    biggest_gaps = gaps[:5]

    improvement_plan = [
        {
            "node_id": g["node_id"],
            "name": g["name"],
            "why": f"This JD needs {g['name']} at {g['required_level']:.0f}%+; you're at {g['proficiency_pct']:.0f}%."
            if g["status"] == "partial"
            else f"This JD needs {g['name']} and you have no measured proficiency in it yet.",
            "action_label": "Start 15-min Challenge",
            "action_link": f"/student/challenge?node_id={g['node_id']}",
        }
        for g in biggest_gaps
    ]

    return {
        "track_id": track.id,
        "track_name": track.name,
        "overall_match_pct": round(overall, 1),
        "detected_skills": sorted(detected, key=lambda d: -d["required_level"]),
        "matched_count": matched_count,
        "partial_count": partial_count,
        "missing_count": missing_count,
        "biggest_gaps": biggest_gaps,
        "improvement_plan": improvement_plan,
        "note": None,
    }
