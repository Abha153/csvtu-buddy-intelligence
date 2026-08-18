"""
Resume Builder — API layer. Every endpoint operates on the current
student's own resume; there's no student_id path param anywhere, so a
student can never read or edit someone else's resume by guessing an ID.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import (
    JDGapSignal,
    Resume,
    ResumeCertification,
    ResumeEducation,
    ResumeExperience,
    ResumeProject,
    User,
    UserRole,
)
from app.schemas import (
    BulkImproveIn,
    ImproveTextIn,
    ImproveTextOut,
    JDAnalyzeIn,
    JDAnalyzeOut,
    ResumeCertificationIn,
    ResumeCertificationOut,
    ResumeEducationIn,
    ResumeEducationOut,
    ResumeExperienceIn,
    ResumeExperienceOut,
    ResumeOut,
    ResumeProjectIn,
    ResumeProjectOut,
    ResumeScoreOut,
    ResumeUpdateIn,
)
from app.services import jd_analyzer as jda
from app.services import resume_engine as re

router = APIRouter(prefix="/api/resume", tags=["resume"])


def _student(current_user: User = Depends(require_role(UserRole.student))) -> User:
    return current_user


# ---------------------------------------------------------------------------
# Resume profile
# ---------------------------------------------------------------------------
@router.get("/me", response_model=ResumeOut)
def get_my_resume(current_user: User = Depends(_student), db: Session = Depends(get_db)):
    return re.get_or_create_resume(db, current_user.id)


@router.put("/me", response_model=ResumeOut)
def update_my_resume(payload: ResumeUpdateIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(resume, field, value)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("/score", response_model=ResumeScoreOut)
def get_my_resume_score(current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    return re.compute_resume_score(db, current_user.id, resume)


# ---------------------------------------------------------------------------
# Education
# ---------------------------------------------------------------------------
@router.post("/education", response_model=ResumeEducationOut, status_code=201)
def add_education(payload: ResumeEducationIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = ResumeEducation(resume_id=resume.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/education/{education_id}", response_model=ResumeEducationOut)
def update_education(education_id: str, payload: ResumeEducationIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_education(db, resume.id, education_id)
    if not item:
        raise HTTPException(status_code=404, detail="Education entry not found")
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/education/{education_id}", status_code=204)
def delete_education(education_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_education(db, resume.id, education_id)
    if item:
        db.delete(item)
        db.commit()
    return None


# ---------------------------------------------------------------------------
# Experience
# ---------------------------------------------------------------------------
@router.post("/experience", response_model=ResumeExperienceOut, status_code=201)
def add_experience(payload: ResumeExperienceIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = ResumeExperience(resume_id=resume.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/experience/{experience_id}", response_model=ResumeExperienceOut)
def update_experience(experience_id: str, payload: ResumeExperienceIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_experience(db, resume.id, experience_id)
    if not item:
        raise HTTPException(status_code=404, detail="Experience entry not found")
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/experience/{experience_id}", status_code=204)
def delete_experience(experience_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_experience(db, resume.id, experience_id)
    if item:
        db.delete(item)
        db.commit()
    return None


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------
@router.post("/projects", response_model=ResumeProjectOut, status_code=201)
def add_project(payload: ResumeProjectIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = ResumeProject(resume_id=resume.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/projects/{project_id}", response_model=ResumeProjectOut)
def update_project(project_id: str, payload: ResumeProjectIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_project(db, resume.id, project_id)
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_project(db, resume.id, project_id)
    if item:
        db.delete(item)
        db.commit()
    return None


# ---------------------------------------------------------------------------
# Certifications
# ---------------------------------------------------------------------------
@router.post("/certifications", response_model=ResumeCertificationOut, status_code=201)
def add_certification(payload: ResumeCertificationIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = ResumeCertification(resume_id=resume.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/certifications/{certification_id}", response_model=ResumeCertificationOut)
def update_certification(certification_id: str, payload: ResumeCertificationIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_certification(db, resume.id, certification_id)
    if not item:
        raise HTTPException(status_code=404, detail="Certification not found")
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/certifications/{certification_id}", status_code=204)
def delete_certification(certification_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    resume = re.get_or_create_resume(db, current_user.id)
    item = re.get_certification(db, resume.id, certification_id)
    if item:
        db.delete(item)
        db.commit()
    return None


# ---------------------------------------------------------------------------
# AI wording improvement
# ---------------------------------------------------------------------------
@router.post("/improve-text", response_model=ImproveTextOut)
def improve_text(payload: ImproveTextIn, current_user: User = Depends(_student)):
    result = re.improve_wording(payload.text, payload.section_type)
    return ImproveTextOut(**result)


@router.post("/improve-text/bulk", response_model=List[ImproveTextOut])
def improve_text_bulk(payload: BulkImproveIn, current_user: User = Depends(_student)):
    results = re.bulk_improve(payload.bullets, payload.section_type)
    return [ImproveTextOut(**r) for r in results]


# ---------------------------------------------------------------------------
# Job Description Gap Analyzer
# ---------------------------------------------------------------------------
def _record_jd_gap_signals(db: Session, student_id: str, biggest_gaps: list) -> None:
    """Upserts one receipt per high-value missing/partial skill this JD
    surfaced, so Skill Passport's gap recommendations can say "a job
    description you analyzed needs this" without storing the JD text
    itself (see JDGapSignal in app/models.py). Only the latest analysis
    per skill is kept."""
    for gap in biggest_gaps:
        existing = (
            db.query(JDGapSignal)
            .filter(JDGapSignal.student_id == student_id, JDGapSignal.node_id == gap["node_id"])
            .first()
        )
        if existing:
            existing.status_at_analysis = gap["status"]
            existing.required_level = gap["required_level"]
        else:
            db.add(
                JDGapSignal(
                    student_id=student_id,
                    node_id=gap["node_id"],
                    node_name=gap["name"],
                    status_at_analysis=gap["status"],
                    required_level=gap["required_level"],
                )
            )
    if biggest_gaps:
        db.commit()


@router.post("/jd-match", response_model=JDAnalyzeOut)
def analyze_job_description(payload: JDAnalyzeIn, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    try:
        result = jda.analyze_job_description(db, current_user.id, payload.job_description)
    except jda.JDAnalyzerError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    _record_jd_gap_signals(db, current_user.id, result.get("biggest_gaps", []))
    return JDAnalyzeOut(**result)
