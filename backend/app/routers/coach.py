"""
AI Academic Coach — API layer.
See app/services/coach_engine.py for the ranking logic.
"""
from datetime import date, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import StudyPlanItem, Subject, User, UserRole
from app.schemas import StudyPlanGenerateRequest, StudyPlanItemOut
from app.services.coach_engine import _current_week_start, generate_weekly_plan

router = APIRouter(prefix="/api/coach", tags=["coach"])


def _to_out(item: StudyPlanItem, db: Session) -> StudyPlanItemOut:
    subject = db.query(Subject).filter(Subject.id == item.subject_id).first()
    return StudyPlanItemOut(
        id=item.id,
        subject_id=item.subject_id,
        subject_name=subject.name if subject else "Unknown",
        week_start_date=item.week_start_date,
        topic=item.topic,
        priority_rank=item.priority_rank,
        reason=item.reason,
        is_completed=item.is_completed,
    )


@router.post("/generate", response_model=List[StudyPlanItemOut])
def generate_plan(
    payload: StudyPlanGenerateRequest,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    items = generate_weekly_plan(
        db, current_user.id, subject_ids=payload.subject_ids, items_per_subject=payload.items_per_subject
    )
    return [_to_out(i, db) for i in items]


@router.get("/weekly", response_model=List[StudyPlanItemOut])
def get_weekly_plan(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    week_start = _current_week_start()
    items = (
        db.query(StudyPlanItem)
        .filter(StudyPlanItem.student_id == current_user.id, StudyPlanItem.week_start_date == week_start)
        .order_by(StudyPlanItem.priority_rank)
        .all()
    )
    if not items:
        items = generate_weekly_plan(db, current_user.id)
    return [_to_out(i, db) for i in items]


@router.patch("/items/{item_id}/complete", response_model=StudyPlanItemOut)
def toggle_item_complete(
    item_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    item = db.query(StudyPlanItem).filter(StudyPlanItem.id == item_id, StudyPlanItem.student_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Study plan item not found")
    item.is_completed = not item.is_completed
    db.commit()
    db.refresh(item)
    return _to_out(item, db)
