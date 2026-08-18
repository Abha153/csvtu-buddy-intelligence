"""
Mock Interview — API layer. See app/services/interview_engine.py for the
deterministic scoring + optional LLM feedback pattern.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db import get_db
from app.models import CareerTrack, User, UserRole
from app.schemas import (
    InterviewAnswerIn,
    InterviewAnswerOut,
    InterviewHistoryItem,
    InterviewQuestionOut,
    InterviewReadinessOut,
    InterviewResultOut,
    InterviewStartIn,
    InterviewStartOut,
)
from app.services import interview_engine as ie

router = APIRouter(prefix="/api/interview", tags=["interview"])


def _as_http_error(exc: ie.InterviewEngineError) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


@router.post("/start", response_model=InterviewStartOut, status_code=201)
def start(
    payload: InterviewStartIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt, first_question, track = ie.start_interview(db, current_user.id, track_id=payload.track_id)
    except ie.InterviewEngineError as exc:
        raise _as_http_error(exc)

    return InterviewStartOut(
        attempt_id=attempt.id,
        track_id=track.id,
        track_name=track.name,
        total_questions=len(attempt.question_ids),
        question=InterviewQuestionOut(**ie.question_out(first_question, 1, len(attempt.question_ids))),
    )


@router.get("/readiness", response_model=InterviewReadinessOut)
def readiness(current_user: User = Depends(require_role(UserRole.student)), db: Session = Depends(get_db)):
    return InterviewReadinessOut(**ie.current_readiness(db, current_user.id))


@router.get("/history/me", response_model=List[InterviewHistoryItem])
def my_history(current_user: User = Depends(require_role(UserRole.student)), db: Session = Depends(get_db)):
    attempts = ie.history_for_student(db, current_user.id)
    out = []
    for a in attempts:
        track = db.query(CareerTrack).filter(CareerTrack.id == a.track_id).first()
        out.append(
            InterviewHistoryItem(
                attempt_id=a.id,
                track_name=track.name if track else "",
                overall_score_pct=a.overall_score_pct or 0.0,
                completed_at=a.completed_at,
            )
        )
    return out


@router.get("/{attempt_id}", response_model=InterviewStartOut)
def resume(
    attempt_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt = ie.get_attempt(db, attempt_id, current_user.id)
    except ie.InterviewEngineError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    track = db.query(CareerTrack).filter(CareerTrack.id == attempt.track_id).first()
    q = ie.current_question(db, attempt)
    if q is None:
        raise HTTPException(status_code=400, detail="All questions answered — call POST /finish to score this attempt.")

    return InterviewStartOut(
        attempt_id=attempt.id,
        track_id=track.id,
        track_name=track.name,
        total_questions=len(attempt.question_ids),
        question=InterviewQuestionOut(**q),
    )


@router.post("/{attempt_id}/answer", response_model=InterviewAnswerOut)
def answer(
    attempt_id: str,
    payload: InterviewAnswerIn,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt = ie.get_attempt(db, attempt_id, current_user.id)
        result = ie.submit_answer(db, attempt, payload.question_id, payload.answer_text)
    except ie.InterviewEngineError as exc:
        raise _as_http_error(exc)

    next_q = InterviewQuestionOut(**result["next_question"]) if result["next_question"] else None
    return InterviewAnswerOut(
        score_pct=result["score_pct"],
        strengths=result["strengths"],
        improvements=result["improvements"],
        model_answer_notes=result["model_answer_notes"],
        ai_used=result["ai_used"],
        answered_so_far=result["answered_so_far"],
        total_questions=result["total_questions"],
        next_question=next_q,
        is_complete=result["is_complete"],
    )


@router.post("/{attempt_id}/finish", response_model=InterviewResultOut)
def finish(
    attempt_id: str,
    current_user: User = Depends(require_role(UserRole.student)),
    db: Session = Depends(get_db),
):
    try:
        attempt = ie.get_attempt(db, attempt_id, current_user.id)
        result = ie.finish_interview(db, attempt)
    except ie.InterviewEngineError as exc:
        raise _as_http_error(exc)

    return InterviewResultOut(**result)
