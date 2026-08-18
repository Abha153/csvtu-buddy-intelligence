"""
Campus Feedback System.

Pitch deck spec: "Students report Wi-Fi, lab, and library issues. Reports
are anonymized and aggregated into a Campus Academic Health dashboard for
administration." Note how `campus_health_dashboard` below never returns
`student_id` — that's what makes the admin view anonymized while still
storing the field for audit/anti-spam purposes.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import FeedbackCategory, FeedbackReport, FeedbackStatus, User, UserRole
from app.schemas import (
    CampusHealthCategoryStat,
    CampusHealthDashboard,
    FeedbackCreate,
    FeedbackOut,
    FeedbackStatusUpdate,
)

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackOut, status_code=201)
def submit_feedback(
    payload: FeedbackCreate,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    report = FeedbackReport(student_id=current_user.id, **payload.model_dump())
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.get("/me", response_model=List[FeedbackOut])
def my_feedback(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    return db.query(FeedbackReport).filter(FeedbackReport.student_id == current_user.id).all()


@router.get("/all", response_model=List[FeedbackOut])
def all_feedback(
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Admin: full list (still without exposing which student filed which report to the frontend)."""
    return db.query(FeedbackReport).order_by(FeedbackReport.created_at.desc()).all()


@router.patch("/{feedback_id}/status", response_model=FeedbackOut)
def update_status(
    feedback_id: str,
    payload: FeedbackStatusUpdate,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    report = db.query(FeedbackReport).filter(FeedbackReport.id == feedback_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Feedback report not found")
    report.status = payload.status
    db.commit()
    db.refresh(report)
    return report


@router.get("/campus-health", response_model=CampusHealthDashboard)
def campus_health_dashboard(
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    reports = db.query(FeedbackReport).all()
    by_category = []
    for category in FeedbackCategory:
        cat_reports = [r for r in reports if r.category == category]
        by_category.append(
            CampusHealthCategoryStat(
                category=category,
                total=len(cat_reports),
                open=sum(1 for r in cat_reports if r.status == FeedbackStatus.open),
                in_review=sum(1 for r in cat_reports if r.status == FeedbackStatus.in_review),
                resolved=sum(1 for r in cat_reports if r.status == FeedbackStatus.resolved),
            )
        )

    return CampusHealthDashboard(
        total_reports=len(reports),
        by_category=by_category,
        open_count=sum(1 for r in reports if r.status == FeedbackStatus.open),
        resolved_count=sum(1 for r in reports if r.status == FeedbackStatus.resolved),
    )
