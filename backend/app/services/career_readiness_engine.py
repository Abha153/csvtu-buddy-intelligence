"""
Career Readiness Indicator — Career Intelligence module.

Deliberately does NOT introduce a new scoring system. This is a thin,
transparent weighted combination of numbers that already exist elsewhere
in the app, each computed by the engine that owns that domain:

    Technical Skills   30%  -> skill_passport_engine (multi-source
                               evidence-backed Skill Passport overall score)
    Career Skills       10%  -> skill_graph_engine (gap-based readiness
                               across the full selected-track skill tree)
    Projects            20%  -> resume_engine's own project-section scorer
    Resume              15%  -> resume_engine's own overall completeness score
    Interview           15%  -> interview_engine (average of last 3 mock
                               interview attempts)
    GitHub/Portfolio    10%  -> count of persisted GithubSkillSignal rows
                               (real evidence from analyzed repos, not a
                               live external call — see github_analyzer.py's
                               own no-persistence design note for why we
                               don't hit the GitHub API just to render a
                               dashboard number)

If a component has no data yet (e.g. no resume, no interviews taken), it
scores 0 for that component rather than being excluded from the weighted
average — a missing section IS a real gap, not something to hide by
re-normalizing weights over just the components that happen to exist.

This is explicitly a "Career Readiness Indicator", not a prediction of
employment outcomes — the API and frontend copy must not claim otherwise.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models import GithubSkillSignal, StudentProfile
from app.services import interview_engine as ie
from app.services import resume_engine as re
from app.services import skill_graph_engine as sge
from app.services import skill_passport_engine as spe

WEIGHTS = {
    "technical_skills": 30.0,
    "projects": 20.0,
    "resume": 15.0,
    "interview": 15.0,
    "career_skills": 10.0,
    "github_portfolio": 10.0,
}

GITHUB_SIGNALS_FOR_FULL_SCORE = 6  # persisted evidence rows -> 100% portfolio component


def _level_for(score: float) -> str:
    if score >= 80:
        return "excellent"
    if score >= 60:
        return "good"
    if score >= 40:
        return "developing"
    return "early"


def compute_readiness(db: Session, student_id: str) -> dict:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    track_id = profile.career_goal_track_id if profile else None

    # --- Technical Skills (Skill Passport overall score) -------------------
    snapshots = spe.get_or_build_snapshots(db, student_id) if track_id else []
    passport_overview = spe.passport_overview(db, student_id, snapshots)
    technical_skills_pct = passport_overview["overall_score"]

    # --- Career Skills (gap-based readiness across the full skill tree) ----
    career_skills_pct = 0.0
    if track_id:
        computed_nodes = sge.compute_graph(db, track_id, student_id)
        if computed_nodes:
            gap_summary = sge.skill_gap_summary(computed_nodes)
            career_skills_pct = gap_summary["overall_readiness_pct"]

    # --- Resume + Projects (reuse resume_engine's own scorers) -------------
    resume = re.get_or_create_resume(db, student_id)
    resume_breakdown = re.compute_resume_score(db, student_id, resume)
    resume_pct = resume_breakdown["overall_pct"]
    projects_pct = re._projects_score(resume)  # same private scorer resume_engine uses internally

    # --- Interview (average of last 3 completed mock interviews) -----------
    interview_readiness = ie.current_readiness(db, student_id)
    interview_pct = interview_readiness["readiness_pct"] or 0.0

    # --- GitHub / Portfolio (persisted evidence, not a live API call) ------
    github_signal_count = db.query(GithubSkillSignal).filter(GithubSkillSignal.student_id == student_id).count()
    github_pct = min(100.0, round((github_signal_count / GITHUB_SIGNALS_FOR_FULL_SCORE) * 100, 1))

    components = {
        "technical_skills": technical_skills_pct,
        "projects": projects_pct,
        "resume": resume_pct,
        "interview": interview_pct,
        "career_skills": career_skills_pct,
        "github_portfolio": github_pct,
    }

    overall = sum(components[key] * (WEIGHTS[key] / 100.0) for key in WEIGHTS)
    overall = round(min(100.0, max(0.0, overall)), 1)

    breakdown = [
        {
            "key": key,
            "label": key.replace("_", " ").title(),
            "score_pct": round(components[key], 1),
            "weight_pct": WEIGHTS[key],
        }
        for key in WEIGHTS
    ]

    notes = []
    if not track_id:
        notes.append("Select a career track to unlock Technical Skills and Career Skills scoring.")
    if interview_readiness["based_on_attempts"] == 0:
        notes.append("No completed mock interviews yet — Interview score is 0 until you complete one.")
    if github_signal_count == 0:
        notes.append("No analyzed GitHub repos yet — GitHub/Portfolio score is 0 until you analyze one.")

    return {
        "score": overall,
        "level": _level_for(overall),
        "breakdown": breakdown,
        "computed_at": datetime.utcnow().isoformat(),
        "has_track": track_id is not None,
        "notes": notes,
    }
