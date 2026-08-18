"""
Marks & Assignments — the raw inputs to the Academic Risk Predictor
(app/services/risk_engine.py). Faculty record scores/submissions; students
view their own.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import Assignment, AssignmentSubmission, Mark, User, UserRole
from app.schemas import (
    AssignmentCreate,
    AssignmentOut,
    AssignmentSubmissionIn,
    MarkCreate,
    MarkOut,
)

router = APIRouter(prefix="/api/academics", tags=["academics"])


# --- Marks -------------------------------------------------------------
@router.post("/marks", response_model=MarkOut, status_code=201)
def record_mark(
    payload: MarkCreate,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    mark = Mark(**payload.model_dump())
    db.add(mark)
    db.commit()
    db.refresh(mark)
    return mark


@router.get("/marks/me", response_model=List[MarkOut])
def my_marks(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    return db.query(Mark).filter(Mark.student_id == current_user.id).all()


@router.get("/marks/student/{student_id}", response_model=List[MarkOut])
def student_marks(
    student_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    return db.query(Mark).filter(Mark.student_id == student_id).all()


# --- Assignments ---------------------------------------------------------
@router.post("/assignments", response_model=AssignmentOut, status_code=201)
def create_assignment(
    payload: AssignmentCreate,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    assignment = Assignment(**payload.model_dump(), created_by=current_user.id)
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/assignments", response_model=List[AssignmentOut])
def list_assignments(subject_id: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Assignment)
    if subject_id:
        query = query.filter(Assignment.subject_id == subject_id)
    return query.all()


@router.post("/assignments/submit", status_code=201)
def submit_assignment(
    payload: AssignmentSubmissionIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(AssignmentSubmission)
        .filter(
            AssignmentSubmission.assignment_id == payload.assignment_id,
            AssignmentSubmission.student_id == current_user.id,
        )
        .first()
    )
    from datetime import datetime

    if existing:
        existing.is_submitted = payload.is_submitted
        existing.score = payload.score
        existing.submitted_at = datetime.utcnow()
        db.commit()
        return {"status": "updated"}

    submission = AssignmentSubmission(
        assignment_id=payload.assignment_id,
        student_id=current_user.id,
        is_submitted=payload.is_submitted,
        score=payload.score,
        submitted_at=datetime.utcnow(),
    )
    db.add(submission)
    db.commit()
    return {"status": "created"}


@router.post("/assignments/mark-submission", status_code=201)
def faculty_mark_submission(
    payload: AssignmentSubmissionIn,
    student_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Faculty records whether a student submitted (and their score) for an assignment."""
    from datetime import datetime

    existing = (
        db.query(AssignmentSubmission)
        .filter(
            AssignmentSubmission.assignment_id == payload.assignment_id,
            AssignmentSubmission.student_id == student_id,
        )
        .first()
    )
    if existing:
        existing.is_submitted = payload.is_submitted
        existing.score = payload.score
        existing.submitted_at = datetime.utcnow()
        db.commit()
        return {"status": "updated"}

    submission = AssignmentSubmission(
        assignment_id=payload.assignment_id,
        student_id=student_id,
        is_submitted=payload.is_submitted,
        score=payload.score,
        submitted_at=datetime.utcnow(),
    )
    db.add(submission)
    db.commit()
    return {"status": "created"}
