"""
Automatic Notice Engine — API layer.
See app/services/notice_engine.py for the classification + ingestion logic.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import Notice, StudentProfile, User, UserRole
from app.schemas import NoticeCreate, NoticeOut
from app.services.notice_engine import create_notice, relevant_to_student
from app.services.connection_manager import manager

router = APIRouter(prefix="/api/notices", tags=["notices"])


@router.get("", response_model=List[NoticeOut])
async def list_notices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notices = db.query(Notice).filter(Notice.is_active == True).order_by(Notice.published_at.desc()).all()  # noqa: E712

    if current_user.role != UserRole.student:
        return notices

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    branch = profile.branch if profile else (current_user.branch or "")
    semester = profile.semester if profile else 0
    return [n for n in notices if relevant_to_student(n, branch, semester)]


@router.post("", response_model=NoticeOut, status_code=201)
async def post_notice(
    payload: NoticeCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    notice = create_notice(
        db,
        title=payload.title,
        description=payload.description,
        source=payload.source,
        created_by=current_user.id,
        source_url=payload.source_url,
        category=payload.category,
        branch_tags=payload.branch_tags,
        semester_tags=payload.semester_tags,
    )

    # Real-time push per the "REST/WebSocket for real-time alerts" spec.
    await manager.broadcast(
        {
            "type": "notice",
            "notice": {
                "id": notice.id,
                "title": notice.title,
                "category": notice.category.value,
                "published_at": notice.published_at.isoformat(),
            },
        }
    )
    return notice


@router.delete("/{notice_id}", status_code=204)
def deactivate_notice(
    notice_id: str,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    notice = db.query(Notice).filter(Notice.id == notice_id).first()
    if notice:
        notice.is_active = False
        db.commit()
    return None
