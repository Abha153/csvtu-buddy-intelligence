"""
Skill Passport — API layer. See app/services/skill_passport_engine.py for
the deterministic evidence-aggregation + scoring engine.

Every route is scoped to `current_user.id` only — there is no
`/skill-passport/{student_id}` route and no student_id request field
anywhere in this file, so there is no way for a student to request another
student's passport even by guessing an ID.
"""
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import CareerTrack, SkillNode, User, UserRole
from app.schemas import (
    SkillEvidenceTimelineItem,
    SkillGapsOut,
    SkillPassportDetailOut,
    SkillPassportEntry,
    SkillPassportOut,
    SkillPassportOverview,
)
from app.services import skill_passport_engine as spe

router = APIRouter(prefix="/api/skill-passport", tags=["skill-passport"])


def _student(current_user: User = Depends(require_role(UserRole.student))) -> User:
    return current_user


def _entry_from_snapshot(node: SkillNode, snap) -> SkillPassportEntry:
    return SkillPassportEntry(
        node_id=node.id,
        name=node.name,
        category=node.category,
        required_level=node.required_level,
        score=snap.score,
        proficiency_level=snap.proficiency_level,
        confidence=snap.confidence,
        status=snap.status,
        evidence_count=snap.evidence_count,
        calculated_at=snap.calculated_at,
    )


def _build_passport_out(db: Session, student: User, snapshots) -> SkillPassportOut:
    overview = spe.passport_overview(db, student.id, snapshots)
    if not snapshots:
        track_id, track_name, note = None, None, None
        if not overview["has_track"]:
            note = "Select a career track in Career Hub to start building your Skill Passport."
        else:
            note = "No evidence yet — complete a 15-min challenge, a mock interview, or add resume/GitHub details to populate your passport."
        return SkillPassportOut(
            track_id=track_id,
            track_name=track_name,
            overview=SkillPassportOverview(**overview),
            skills=[],
            note=note,
        )

    node_ids = [s.node_id for s in snapshots]
    nodes = {n.id: n for n in db.query(SkillNode).filter(SkillNode.id.in_(node_ids)).all()}
    track = db.query(CareerTrack).filter(CareerTrack.id == nodes[snapshots[0].node_id].track_id).first() if nodes else None

    entries = [_entry_from_snapshot(nodes[s.node_id], s) for s in snapshots if s.node_id in nodes]
    entries.sort(key=lambda e: (-e.score, e.category, e.name))

    return SkillPassportOut(
        track_id=track.id if track else None,
        track_name=track.name if track else None,
        overview=SkillPassportOverview(**overview),
        skills=entries,
        note=None,
    )


@router.get("/", response_model=SkillPassportOut)
def get_passport(current_user: User = Depends(_student), db: Session = Depends(get_db)):
    snapshots = spe.get_or_build_snapshots(db, current_user.id)
    return _build_passport_out(db, current_user, snapshots)


@router.post("/recalculate", response_model=SkillPassportOut)
def recalculate_passport(current_user: User = Depends(_student), db: Session = Depends(get_db)):
    snapshots = spe.recalculate(db, current_user.id)
    return _build_passport_out(db, current_user, snapshots)


@router.get("/gaps", response_model=SkillGapsOut)
def get_gaps(current_user: User = Depends(_student), db: Session = Depends(get_db)):
    return SkillGapsOut(**spe.skill_gaps(db, current_user.id))


@router.get("/timeline", response_model=List[SkillEvidenceTimelineItem])
def get_timeline(current_user: User = Depends(_student), db: Session = Depends(get_db), limit: int = 30):
    return spe.evidence_timeline(db, current_user.id, limit=min(max(limit, 1), 100))


@router.get("/skills/{node_id}", response_model=SkillPassportDetailOut)
def get_skill_detail(node_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    node = db.query(SkillNode).filter(SkillNode.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Skill not found.")

    snapshots = {s.node_id: s for s in spe.get_or_build_snapshots(db, current_user.id)}
    snap = snapshots.get(node_id)
    if snap is None:
        raise HTTPException(status_code=404, detail="This skill isn't part of your current career track's passport.")

    contributions = (snap.explanation or {}).get("contributions", [])
    present_sources = {c["source"] for c in contributions}
    all_sources = {"challenge", "interview", "github", "resume"}
    missing_sources = sorted(all_sources - present_sources)

    latest_evidence_at = None
    if contributions:
        latest_evidence_at = max(
            (datetime.fromisoformat(c["occurred_at"]) for c in contributions if c.get("occurred_at")), default=None
        )
    recommended_action = spe.recommendation_for(node, snap, latest_evidence_at)

    return SkillPassportDetailOut(
        node_id=node.id,
        name=node.name,
        category=node.category,
        required_level=node.required_level,
        score=snap.score,
        proficiency_level=snap.proficiency_level,
        confidence=snap.confidence,
        status=snap.status,
        evidence_count=snap.evidence_count,
        calculated_at=snap.calculated_at,
        contributions=contributions,
        missing_evidence_sources=missing_sources,
        recommended_action=recommended_action,
        score_history=spe.score_history(db, current_user.id, node_id),
    )


@router.get("/skills/{node_id}/evidence", response_model=List[SkillEvidenceTimelineItem])
def get_skill_evidence(node_id: str, current_user: User = Depends(_student), db: Session = Depends(get_db)):
    node = db.query(SkillNode).filter(SkillNode.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Skill not found.")
    return spe.evidence_timeline(db, current_user.id, node_id=node_id, limit=100)
