"""
Attendance Dispute Workflow.

Pitch deck spec: "Student flags wrongly marked absence → Faculty review +
status tracker."
"""
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import AttendanceDispute, AttendanceRecord, AttendanceStatus, DisputeStatus, User, UserRole
from app.schemas import DisputeCreate, DisputeOut, DisputeReview

router = APIRouter(prefix="/api/disputes", tags=["disputes"])


@router.post("", response_model=DisputeOut, status_code=201)
def create_dispute(
    payload: DisputeCreate,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    record = db.query(AttendanceRecord).filter(AttendanceRecord.id == payload.attendance_record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    if record.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only dispute your own attendance records")

    dispute = AttendanceDispute(
        attendance_record_id=payload.attendance_record_id,
        student_id=current_user.id,
        reason=payload.reason,
    )
    db.add(dispute)
    db.commit()
    db.refresh(dispute)
    return dispute


@router.get("/me", response_model=List[DisputeOut])
def my_disputes(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    return db.query(AttendanceDispute).filter(AttendanceDispute.student_id == current_user.id).all()


@router.get("/queue", response_model=List[DisputeOut])
def review_queue(
    status_filter: DisputeStatus = DisputeStatus.pending,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    return db.query(AttendanceDispute).filter(AttendanceDispute.status == status_filter).all()


@router.patch("/{dispute_id}", response_model=DisputeOut)
def review_dispute(
    dispute_id: str,
    payload: DisputeReview,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    dispute = db.query(AttendanceDispute).filter(AttendanceDispute.id == dispute_id).first()
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")

    dispute.status = payload.status
    dispute.faculty_comment = payload.faculty_comment
    dispute.reviewed_by = current_user.id
    dispute.resolved_at = datetime.utcnow()

    # Approving a dispute corrects the underlying attendance record.
    if payload.status == DisputeStatus.approved:
        record = db.query(AttendanceRecord).filter(AttendanceRecord.id == dispute.attendance_record_id).first()
        if record:
            record.status = AttendanceStatus.present

    db.commit()
    db.refresh(dispute)
    return dispute
