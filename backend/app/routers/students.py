"""
Single Student Profile.

Pitch deck spec: "semester, subjects, attendance, marks, skills, goals —
entered once, used across every module." This router owns that profile;
every other module (attendance, coach, risk, career, opportunities) reads
from it rather than asking the student to re-enter anything.
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import StudentProfile, User, UserRole
from app.schemas import StudentFullProfile, StudentProfileOut, StudentProfileUpdate, UserOut

router = APIRouter(prefix="/api/students", tags=["students"])


@router.get("/me", response_model=StudentFullProfile)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=400, detail="Only student accounts have a student profile")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    return StudentFullProfile(user=UserOut.model_validate(current_user), profile=profile)


@router.put("/me", response_model=StudentProfileOut)
def update_my_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=400, detail="Only student accounts have a student profile")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    return profile


@router.get("", response_model=List[UserOut])
def list_students(
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Faculty/Admin: list students, optionally filtered by branch/semester."""
    query = db.query(User).filter(User.role == UserRole.student)
    if branch:
        query = query.filter(User.branch == branch)
    students = query.all()
    if semester:
        ids = {
            p.user_id
            for p in db.query(StudentProfile).filter(StudentProfile.semester == semester).all()
        }
        students = [s for s in students if s.id in ids]
    return students


@router.get("/{student_id}", response_model=StudentFullProfile)
def get_student_profile(
    student_id: str,
    current_user: User = Depends(require_role(UserRole.faculty, UserRole.admin)),
    db: Session = Depends(get_db),
):
    """Faculty/Admin: view a specific student's profile (e.g. before a dispute review)."""
    user = db.query(User).filter(User.id == student_id, User.role == UserRole.student).first()
    if not user:
        raise HTTPException(status_code=404, detail="Student not found")
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    return StudentFullProfile(user=UserOut.model_validate(user), profile=profile)
