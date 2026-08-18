"""
Career & Skill Roadmap — Career Intelligence module.

Two complementary views hang off the same CareerTrack:
  - CareerMilestone: the existing semester-wise roadmap (unchanged).
  - SkillNode / StudentSkillProficiency: the newer proficiency-based Skill
    Graph, Skill Gap table, and Next Best Action engine (see
    app/services/skill_graph_engine.py — everything here is deterministic
    arithmetic, no LLM calls).

Switching careers is just POST /api/career/goal again with a different
track_id — a student is never locked into their first choice.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import CareerMilestone, CareerTrack, SkillNode, StudentProfile, User, UserRole
from app.schemas import (
    CareerGoalSelect,
    CareerMilestoneOut,
    CareerReadinessOut,
    CareerTrackOut,
    NextBestActionOut,
    PracticeLogOut,
    RoadmapMilestoneProgress,
    RoadmapOut,
    SkillGapSummaryOut,
    SkillGraphOut,
    SkillNodeOut,
    WeeklyMissionOut,
)
from app.services import career_readiness_engine as cre
from app.services import skill_graph_engine as sge
from app.services import weekly_mission_engine as wme

router = APIRouter(prefix="/api/career", tags=["career"])


def _track_out(track: CareerTrack) -> CareerTrackOut:
    """Attach the computed slug/icon (see sge.track_slug/track_icon) —
    CareerTrack itself has no slug/icon column, deliberately, to avoid a
    schema migration this project has no tooling for."""
    return CareerTrackOut(
        id=track.id,
        name=track.name,
        description=track.description,
        slug=sge.track_slug(track.name),
        icon=sge.track_icon(track.name),
    )


@router.get("/tracks", response_model=List[CareerTrackOut])
def list_tracks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tracks = db.query(CareerTrack).all()
    return [_track_out(t) for t in tracks]


@router.post("/tracks", response_model=CareerTrackOut, status_code=201)
def create_track(
    name: str,
    description: str = "",
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    track = CareerTrack(name=name, description=description)
    db.add(track)
    db.commit()
    db.refresh(track)
    return _track_out(track)


@router.post("/milestones", response_model=CareerMilestoneOut, status_code=201)
def create_milestone(
    track_id: str,
    semester: int,
    title: str,
    description: str = "",
    required_skills: List[str] = None,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: Session = Depends(get_db),
):
    milestone = CareerMilestone(
        track_id=track_id,
        semester=semester,
        title=title,
        description=description,
        required_skills=required_skills or [],
    )
    db.add(milestone)
    db.commit()
    db.refresh(milestone)
    return milestone


@router.post("/goal", response_model=CareerTrackOut)
def select_goal(
    payload: CareerGoalSelect,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    track = db.query(CareerTrack).filter(CareerTrack.id == payload.track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Career track not found")

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile:
        profile = StudentProfile(user_id=current_user.id)
        db.add(profile)
    profile.career_goal_track_id = track.id
    db.commit()
    return _track_out(track)


@router.get("/roadmap/me", response_model=RoadmapOut)
def my_roadmap(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile or not profile.career_goal_track_id:
        raise HTTPException(status_code=400, detail="Select a career goal track first via POST /api/career/goal")

    track = db.query(CareerTrack).filter(CareerTrack.id == profile.career_goal_track_id).first()
    milestones = (
        db.query(CareerMilestone)
        .filter(CareerMilestone.track_id == track.id)
        .order_by(CareerMilestone.semester)
        .all()
    )

    student_skills = {s.strip().lower() for s in (profile.skills or [])}
    progress = []
    for m in milestones:
        required = {s.strip().lower() for s in (m.required_skills or [])}
        matched = student_skills & required
        missing = required - student_skills
        pct = round(len(matched) / len(required) * 100, 2) if required else 100.0
        progress.append(
            RoadmapMilestoneProgress(
                milestone=CareerMilestoneOut.model_validate(m),
                is_current_or_past=m.semester <= profile.semester,
                matched_skills=sorted(matched),
                missing_skills=sorted(missing),
                skill_match_percentage=pct,
            )
        )

    return RoadmapOut(track=_track_out(track), milestones=progress)


# ---------------------------------------------------------------------------
# Skill Graph / Skill Gap / Next Best Action
# ---------------------------------------------------------------------------
def _get_track_or_404(db: Session, track_id: str) -> CareerTrack:
    track = db.query(CareerTrack).filter(CareerTrack.id == track_id).first()
    if not track:
        raise HTTPException(status_code=404, detail="Career track not found")
    return track


@router.get("/tracks/{track_id}/skill-graph", response_model=SkillGraphOut)
def skill_graph(
    track_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    track = _get_track_or_404(db, track_id)
    computed = sge.compute_graph(db, track_id, current_user.id)
    nodes = [SkillNodeOut(**c.to_dict()) for c in computed]
    return SkillGraphOut(track=_track_out(track), nodes=nodes)


@router.get("/tracks/{track_id}/skill-gap", response_model=SkillGapSummaryOut)
def skill_gap(
    track_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    track = _get_track_or_404(db, track_id)
    computed = sge.compute_graph(db, track_id, current_user.id)
    summary = sge.skill_gap_summary(computed)
    return SkillGapSummaryOut(track=_track_out(track), **summary)


@router.get("/weekly-mission", response_model=WeeklyMissionOut)
def weekly_mission(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    """This week's mission checklist. Generated once per (student, week)
    on first view; every item's progress is computed live from real
    evidence tables, never a stored 'done' flag."""
    return WeeklyMissionOut(**wme.weekly_mission_status(db, current_user.id))


@router.get("/readiness", response_model=CareerReadinessOut)
def career_readiness(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    """Career Readiness Indicator — a transparent weighted combination of
    Skill Passport, Career Skills, Resume, Projects, Interview, and
    GitHub/Portfolio scores. Not a prediction of employment outcomes."""
    return CareerReadinessOut(**cre.compute_readiness(db, current_user.id))


@router.get("/next-best-action", response_model=NextBestActionOut)
def next_best_action(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    if not profile or not profile.career_goal_track_id:
        raise HTTPException(status_code=400, detail="Select a career first via POST /api/career/goal")

    nba = sge.pick_next_best_action(db, profile.career_goal_track_id, current_user.id)
    if nba is None:
        # Everything mastered — a success state, not an error, so we return
        # a clearly-flagged "no gaps left" response instead of a 404.
        return NextBestActionOut(
            title="You're on track",
            why="Every skill in this path is currently at or above its required level.",
            reward_xp=0,
            node_id="",
            node_slug="",
            category="",
            current_proficiency=100.0,
            required_level=100.0,
        )
    return NextBestActionOut(**nba)


@router.post("/skill-nodes/{node_id}/practice", response_model=PracticeLogOut)
def log_practice(
    node_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    """
    'Start 15-min Challenge' → this is what fires on completion. It logs a
    deterministic +12% proficiency bump — an honest stand-in for a future
    real assessment engine, not a graded quiz.
    """
    node = db.query(SkillNode).filter(SkillNode.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Skill node not found")
    if node.is_role:
        raise HTTPException(status_code=400, detail="Role nodes don't track proficiency directly")

    row = sge.log_practice_session(db, current_user.id, node_id)

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == current_user.id).first()
    next_nba = None
    if profile and profile.career_goal_track_id:
        nba_dict = sge.pick_next_best_action(db, profile.career_goal_track_id, current_user.id)
        if nba_dict:
            next_nba = NextBestActionOut(**nba_dict)

    return PracticeLogOut(node_id=row.node_id, proficiency_pct=round(row.proficiency_pct, 1), next_best_action=next_nba)
