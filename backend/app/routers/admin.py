"""
Admin — campus-wide overview stats used on the admin dashboard landing page.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import (
    AttendanceDispute,
    DisputeStatus,
    FeedbackReport,
    FeedbackStatus,
    Notice,
    RiskLevel,
    RiskSnapshot,
    User,
    UserRole,
)
from app.schemas import AdminOverview, UserOut
from typing import List

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverview)
def admin_overview(
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    total_students = db.query(User).filter(User.role == UserRole.student).count()
    total_faculty = db.query(User).filter(User.role == UserRole.faculty).count()
    total_notices = db.query(Notice).filter(Notice.is_active == True).count()  # noqa: E712
    open_disputes = db.query(AttendanceDispute).filter(AttendanceDispute.status == DisputeStatus.pending).count()
    at_risk_students = (
        db.query(RiskSnapshot.student_id).filter(RiskSnapshot.risk_level == RiskLevel.high).distinct().count()
    )
    open_feedback = db.query(FeedbackReport).filter(FeedbackReport.status == FeedbackStatus.open).count()

    return AdminOverview(
        total_students=total_students,
        total_faculty=total_faculty,
        total_notices=total_notices,
        open_disputes=open_disputes,
        at_risk_students=at_risk_students,
        open_feedback=open_feedback,
    )


@router.get("/users", response_model=List[UserOut])
def list_all_users(
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    return db.query(User).all()


@router.patch("/users/{user_id}/deactivate", response_model=UserOut)
def deactivate_user(
    user_id: str,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_active = False
        db.commit()
        db.refresh(user)
    return user
