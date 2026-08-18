"""
Opportunity Radar — API layer.
See app/services/opportunity_matcher.py for the eligibility/match logic.
"""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import Opportunity, StudentProfile, User, UserRole
from app.schemas import OpportunityCreate, OpportunityMatchOut, OpportunityOut
from app.services.opportunity_matcher import get_matched_opportunities

router = APIRouter(prefix="/api/opportunities", tags=["opportunities"])


@router.post("", response_model=OpportunityOut, status_code=201)
def create_opportunity(
    payload: OpportunityCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    opp = Opportunity(**payload.model_dump(), posted_by=current_user.id)
    db.add(opp)
    db.commit()
    db.refresh(opp)
    return opp


@router.get("", response_model=List[OpportunityOut])
def list_all_opportunities(db: Session = Depends(get_db), current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty))):
    return db.query(Opportunity).order_by(Opportunity.created_at.desc()).all()


@router.get("/matched", response_model=List[OpportunityMatchOut])
def matched_opportunities(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    branch = profile.branch if profile else (current_user.branch or "")
    semester = profile.semester if profile else 1
    skills = profile.skills if profile else []

    results = get_matched_opportunities(db, branch, semester, skills)
    return [
        OpportunityMatchOut(opportunity=OpportunityOut.model_validate(r["opportunity"]), match_percentage=r["match_percentage"])
        for r in results
    ]
