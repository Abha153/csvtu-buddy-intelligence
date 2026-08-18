"""
GitHub / Project Analyzer — API layer.
See app/services/github_analyzer.py for the real GitHub API integration,
scoring, and skill-evidence matching against the existing SkillNode graph.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import GithubSkillSignal, User, UserRole
from app.schemas import GithubAnalyzeIn, GithubAnalyzeOut
from app.services import github_analyzer as ga

router = APIRouter(prefix="/api/github", tags=["github"])


def _record_skill_passport_evidence(db: Session, student_id: str, repo_full_name: str, detected_skills: list) -> None:
    """Upserts one receipt per detected skill so Skill Passport has GitHub
    evidence to draw on, without storing the rest of the analysis (see
    GithubSkillSignal in app/models.py). Re-analyzing the same repo updates
    `detected_at` instead of piling up duplicate rows."""
    for skill in detected_skills:
        existing = (
            db.query(GithubSkillSignal)
            .filter(
                GithubSkillSignal.student_id == student_id,
                GithubSkillSignal.node_id == skill["node_id"],
                GithubSkillSignal.repo_full_name == repo_full_name,
            )
            .first()
        )
        if existing:
            existing.detail = skill["evidence"]
        else:
            db.add(
                GithubSkillSignal(
                    student_id=student_id,
                    node_id=skill["node_id"],
                    repo_full_name=repo_full_name,
                    detail=skill["evidence"],
                )
            )
    if detected_skills:
        db.commit()


@router.post("/analyze", response_model=GithubAnalyzeOut)
def analyze(
    payload: GithubAnalyzeIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        result = ga.analyze_repo(db, current_user.id, payload.repo_url)
    except ga.GithubAnalyzerError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))

    _record_skill_passport_evidence(db, current_user.id, result["repo_full_name"], result["detected_skills"])
    return GithubAnalyzeOut(**result)
