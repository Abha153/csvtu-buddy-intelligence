"""
Academic Risk Predictor — API layer.
See app/services/risk_engine.py for the scoring logic.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import RiskLevel, RiskSnapshot, Subject, User, UserRole
from app.schemas import RiskOverview, RiskSnapshotOut
from app.services.risk_engine import compute_and_store_risk_for_student

router = APIRouter(prefix="/api/risk", tags=["risk"])


def _build_overview(db: Session, student_id: str) -> RiskOverview:
    # Latest snapshot per subject
    snapshots = (
        db.query(RiskSnapshot)
        .filter(RiskSnapshot.student_id == student_id)
        .order_by(RiskSnapshot.computed_at.desc())
        .all()
    )
    latest_by_subject = {}
    for s in snapshots:
        if s.subject_id not in latest_by_subject:
            latest_by_subject[s.subject_id] = s

    subject_rows = []
    for subject_id, snap in latest_by_subject.items():
        subject = db.query(Subject).filter(Subject.id == subject_id).first()
        subject_rows.append(
            RiskSnapshotOut(
                subject_id=subject_id,
                subject_name=subject.name if subject else "Unknown",
                risk_score=snap.risk_score,
                risk_level=snap.risk_level,
                factors=snap.factors,
                computed_at=snap.computed_at,
            )
        )

    overall = round(sum(r.risk_score for r in subject_rows) / len(subject_rows), 2) if subject_rows else 0.0
    if overall >= 65:
        overall_level = RiskLevel.high
    elif overall >= 35:
        overall_level = RiskLevel.medium
    else:
        overall_level = RiskLevel.low

    return RiskOverview(overall_risk_score=overall, overall_risk_level=overall_level, subjects=subject_rows)


@router.post("/recompute", response_model=RiskOverview)
def recompute_my_risk(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    compute_and_store_risk_for_student(db, current_user.id)
    return _build_overview(db, current_user.id)


@router.get("/me", response_model=RiskOverview)
def my_risk(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    overview = _build_overview(db, current_user.id)
    if not overview.subjects:
        compute_and_store_risk_for_student(db, current_user.id)
        overview = _build_overview(db, current_user.id)
    return overview


@router.get("/student/{student_id}", response_model=RiskOverview)
def student_risk(
    student_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    return _build_overview(db, student_id)


@router.get("/at-risk-students", response_model=List[str])
def list_at_risk_students(
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Student IDs with at least one subject currently flagged high risk."""
    rows = (
        db.query(RiskSnapshot.student_id)
        .filter(RiskSnapshot.risk_level == RiskLevel.high)
        .distinct()
        .all()
    )
    return [r[0] for r in rows]
