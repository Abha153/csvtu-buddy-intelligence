"""
15-Minute Skill Challenge — API layer.
See app/services/challenge_engine.py for selection/scoring/mastery logic.

Flow:
    POST /api/challenges/start                -> attempt_id + question 1
    POST /api/challenges/{id}/answer          -> feedback + question 2..10
    POST /api/challenges/{id}/finish          -> score, XP, mastery update
    GET  /api/challenges/{id}                 -> resume an in-progress attempt
    GET  /api/challenges/history/me           -> past completed attempts

    POST /api/challenges/questions            -> admin/faculty: add a question
    GET  /api/challenges/questions/{node_id}  -> admin/faculty: view a node's bank
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db import get_db
from app.models import CareerTrack, QuizQuestion, SkillNode, User, UserRole
from app.schemas import (
    ChallengeAnswerIn,
    ChallengeAnswerOut,
    ChallengeHistoryItem,
    ChallengeQuestionOut,
    ChallengeResultOut,
    ChallengeStartIn,
    ChallengeStartOut,
    QuizQuestionCreate,
    QuizQuestionOut,
)
from app.services import challenge_engine as ce

router = APIRouter(prefix="/api/challenges", tags=["challenges"])


def _as_http_error(exc: ce.ChallengeEngineError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


@router.post("/start", response_model=ChallengeStartOut, status_code=201)
def start(
    payload: ChallengeStartIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt, first_question, node, track = ce.start_challenge(
            db, current_user.id, track_id=payload.track_id, node_id=payload.node_id
        )
    except ce.ChallengeEngineError as exc:
        raise _as_http_error(exc)

    return ChallengeStartOut(
        attempt_id=attempt.id,
        node_id=node.id,
        node_name=node.name,
        track_id=track.id,
        track_name=track.name,
        total_questions=len(attempt.question_ids),
        time_limit_seconds=ce.TIME_LIMIT_SECONDS,
        question=ChallengeQuestionOut(**ce.question_out(first_question, 1, len(attempt.question_ids))),
    )


@router.get("/history/me", response_model=List[ChallengeHistoryItem])
def my_history(
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    attempts = ce.history_for_student(db, current_user.id)
    out = []
    for a in attempts:
        node = db.query(SkillNode).filter(SkillNode.id == a.node_id).first()
        track = db.query(CareerTrack).filter(CareerTrack.id == a.track_id).first()
        total = len(a.question_ids)
        out.append(
            ChallengeHistoryItem(
                attempt_id=a.id,
                node_name=node.name if node else "",
                track_name=track.name if track else "",
                correct_count=a.correct_count,
                total_questions=total,
                score_pct=round((a.correct_count / total) * 100, 1) if total else 0.0,
                xp_earned=a.xp_earned,
                completed_at=a.completed_at,
            )
        )
    return out


@router.get("/{attempt_id}", response_model=ChallengeStartOut)
def resume(
    attempt_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    """Resume an in-progress attempt — returns the next unanswered question."""
    try:
        attempt = ce.get_attempt(db, attempt_id, current_user.id)
    except ce.ChallengeEngineError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    node = db.query(SkillNode).filter(SkillNode.id == attempt.node_id).first()
    track = db.query(CareerTrack).filter(CareerTrack.id == attempt.track_id).first()
    q = ce.current_question(db, attempt)
    if q is None:
        raise HTTPException(status_code=400, detail="All questions answered — call POST /finish to score this attempt.")

    return ChallengeStartOut(
        attempt_id=attempt.id,
        node_id=node.id,
        node_name=node.name,
        track_id=track.id,
        track_name=track.name,
        total_questions=len(attempt.question_ids),
        time_limit_seconds=ce.TIME_LIMIT_SECONDS,
        question=ChallengeQuestionOut(**q),
    )


@router.post("/{attempt_id}/answer", response_model=ChallengeAnswerOut)
def answer(
    attempt_id: str,
    payload: ChallengeAnswerIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt = ce.get_attempt(db, attempt_id, current_user.id)
        result = ce.submit_answer(db, attempt, payload.question_id, payload.selected_option)
    except ce.ChallengeEngineError as exc:
        raise _as_http_error(exc)

    next_q = ChallengeQuestionOut(**result["next_question"]) if result["next_question"] else None
    return ChallengeAnswerOut(
        is_correct=result["is_correct"],
        correct_option=result["correct_option"],
        explanation=result["explanation"],
        correct_count_so_far=result["correct_count_so_far"],
        answered_so_far=result["answered_so_far"],
        total_questions=result["total_questions"],
        next_question=next_q,
        is_complete=result["is_complete"],
    )


@router.post("/{attempt_id}/finish", response_model=ChallengeResultOut)
def finish(
    attempt_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt = ce.get_attempt(db, attempt_id, current_user.id)
        result = ce.finish_challenge(db, attempt)
    except ce.ChallengeEngineError as exc:
        raise _as_http_error(exc)

    return ChallengeResultOut(**result)


# ---------------------------------------------------------------------------
# Question bank management (admin/faculty)
# ---------------------------------------------------------------------------
@router.post("/questions", response_model=QuizQuestionOut, status_code=201)
def add_question(
    payload: QuizQuestionCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    node = db.query(SkillNode).filter(SkillNode.id == payload.node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Skill node not found")
    if node.is_role:
        raise HTTPException(status_code=400, detail="Role nodes can't have questions")

    question = QuizQuestion(
        node_id=payload.node_id,
        question_text=payload.question_text,
        option_a=payload.option_a,
        option_b=payload.option_b,
        option_c=payload.option_c,
        option_d=payload.option_d,
        correct_option=payload.correct_option.upper(),
        explanation=payload.explanation,
        difficulty=payload.difficulty,
        created_by=current_user.id,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.get("/questions/{node_id}", response_model=List[QuizQuestionOut])
def list_questions(
    node_id: str,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    return (
        db.query(QuizQuestion)
        .filter(QuizQuestion.node_id == node_id, QuizQuestion.is_active == True)  # noqa: E712
        .all()
    )


@router.delete("/questions/{question_id}", status_code=204)
def deactivate_question(
    question_id: str,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.faculty)),
    db: Session = Depends(get_db),
):
    question = db.query(QuizQuestion).filter(QuizQuestion.id == question_id).first()
    if question:
        question.is_active = False
        db.commit()
    return None
