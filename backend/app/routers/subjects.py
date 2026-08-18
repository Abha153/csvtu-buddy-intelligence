"""
Subjects & enrollment — shared reference data that the Attendance, Risk,
and AI Coach modules all read from.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import Enrollment, Subject, User, UserRole
from app.schemas import EnrollmentCreate, EnrollmentOut, SubjectCreate, SubjectOut

router = APIRouter(prefix="/api/subjects", tags=["subjects"])


@router.get("", response_model=List[SubjectOut])
def list_subjects(
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Subject)
    if branch:
        query = query.filter(Subject.branch == branch)
    if semester:
        query = query.filter(Subject.semester == semester)
    return query.all()


@router.post("", response_model=SubjectOut, status_code=201)
def create_subject(
    payload: SubjectCreate,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    if db.query(Subject).filter(Subject.code == payload.code).first():
        raise HTTPException(status_code=400, detail="A subject with this code already exists")
    subject = Subject(
        code=payload.code,
        name=payload.name,
        branch=payload.branch,
        semester=payload.semester,
        credits=payload.credits,
        syllabus_topics=[t.model_dump() for t in payload.syllabus_topics],
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@router.get("/mine", response_model=List[EnrollmentOut])
def get_my_enrollments(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    return db.query(Enrollment).filter(Enrollment.student_id == current_user.id).all()


@router.post("/enroll", response_model=EnrollmentOut, status_code=201)
def enroll_student(
    payload: EnrollmentCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    subject = db.query(Subject).filter(Subject.id == payload.subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    existing = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == payload.student_id, Enrollment.subject_id == payload.subject_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Student is already enrolled in this subject")

    enrollment = Enrollment(student_id=payload.student_id, subject_id=payload.subject_id, semester=payload.semester)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/{subject_id}/students", response_model=List[str])
def list_enrolled_student_ids(
    subject_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Used by faculty UIs to build the attendance-marking roster for a subject."""
    rows = db.query(Enrollment).filter(Enrollment.subject_id == subject_id).all()
    return [r.student_id for r in rows]
