"""
Attendance Intelligence — API layer.
See app/services/attendance_engine.py for the percentage/shortage math.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import AttendanceRecord, AttendanceStatus, User, UserRole
from app.schemas import (
    AttendanceBulkMarkIn,
    AttendanceMarkIn,
    AttendanceOverview,
    AttendanceRecordOut,
)
from app.services.attendance_engine import get_attendance_overview

router = APIRouter(prefix="/api/attendance", tags=["attendance"])


@router.get("/me", response_model=AttendanceOverview)
def my_attendance(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    return get_attendance_overview(db, current_user.id)


@router.get("/student/{student_id}", response_model=AttendanceOverview)
def student_attendance(
    student_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    return get_attendance_overview(db, student_id)


@router.post("/mark", response_model=AttendanceRecordOut, status_code=201)
def mark_attendance(
    payload: AttendanceMarkIn,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(AttendanceRecord)
        .filter(
            AttendanceRecord.student_id == payload.student_id,
            AttendanceRecord.subject_id == payload.subject_id,
            AttendanceRecord.date == payload.date,
        )
        .first()
    )
    if existing:
        existing.status = payload.status
        existing.marked_by = current_user.id
        db.commit()
        db.refresh(existing)
        return existing

    record = AttendanceRecord(
        student_id=payload.student_id,
        subject_id=payload.subject_id,
        date=payload.date,
        status=payload.status,
        marked_by=current_user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/mark-bulk", response_model=List[AttendanceRecordOut], status_code=201)
def mark_attendance_bulk(
    payload: AttendanceBulkMarkIn,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """One call to mark an entire class roster for a single lecture/date."""
    results = []
    for entry in payload.records:
        student_id = entry["student_id"]
        status_val = AttendanceStatus(entry["status"])

        existing = (
            db.query(AttendanceRecord)
            .filter(
                AttendanceRecord.student_id == student_id,
                AttendanceRecord.subject_id == payload.subject_id,
                AttendanceRecord.date == payload.date,
            )
            .first()
        )
        if existing:
            existing.status = status_val
            existing.marked_by = current_user.id
            record = existing
        else:
            record = AttendanceRecord(
                student_id=student_id,
                subject_id=payload.subject_id,
                date=payload.date,
                status=status_val,
                marked_by=current_user.id,
            )
            db.add(record)
        results.append(record)

    db.commit()
    for r in results:
        db.refresh(r)
    return results


@router.get("/records/{subject_id}", response_model=List[AttendanceRecordOut])
def get_subject_records(
    subject_id: str,
    on_date: str = None,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    query = db.query(AttendanceRecord).filter(AttendanceRecord.subject_id == subject_id)
    if on_date:
        query = query.filter(AttendanceRecord.date == on_date)
    return query.all()
