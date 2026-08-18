"""
Mock Interview engine.

Scoring is deterministic and transparent by default: each InterviewQuestion
carries a `key_points` list (the things a strong answer should touch on),
and an answer's score is the fraction of those key points actually present
in the student's text, with a penalty for very short answers so a lucky
keyword drop in a three-word answer can't score 100%. The score is NEVER
produced by an LLM — that would make it an unauditable black box. What an
optional LLM call CAN do (same graceful-fallback pattern as
resume_engine.improve_wording — no key configured or any failure falls
back silently) is rewrite the strengths/improvements bullets to read more
naturally, while being fed the deterministic matched/missing key points as
ground truth so it can't invent feedback unrelated to what was actually
said.

No timer, unlike the 15-min Challenge — a mock interview is meant to be
answered thoughtfully, not against a clock.
"""
import json
import random
from datetime import datetime
from typing import List, Optional, Tuple

import requests
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    CareerTrack,
    InterviewAnswer,
    InterviewAttempt,
    InterviewAttemptStatus,
    InterviewQuestion,
    StudentProfile,
)

QUESTIONS_PER_INTERVIEW = 5
MIN_QUESTIONS_TO_START = 3
SHORT_ANSWER_WORD_THRESHOLD = 15
SHORT_ANSWER_SCORE_CAP = 35.0


class InterviewEngineError(ValueError):
    pass


# ---------------------------------------------------------------------------
# Track resolution + question selection
# ---------------------------------------------------------------------------
def resolve_track(db: Session, student_id: str, track_id: Optional[str] = None) -> CareerTrack:
    if not track_id:
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
        if not profile or not profile.career_goal_track_id:
            raise InterviewEngineError("Select a career track first (Career Hub) — interview questions are scoped to your path.")
        track_id = profile.career_goal_track_id
    track = db.query(CareerTrack).filter(CareerTrack.id == track_id).first()
    if not track:
        raise InterviewEngineError("Career track not found.")
    return track


def _pick_questions(db: Session, track_id: str, count: int = QUESTIONS_PER_INTERVIEW) -> List[InterviewQuestion]:
    pool = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.track_id == track_id, InterviewQuestion.is_active == True)  # noqa: E712
        .all()
    )
    random.shuffle(pool)
    return pool[:count]


def question_out(question: InterviewQuestion, index: int, total: int) -> dict:
    return {
        "question_id": question.id,
        "index": index,
        "total": total,
        "category": question.category.value,
        "question_text": question.question_text,
    }


# ---------------------------------------------------------------------------
# Deterministic scoring
# ---------------------------------------------------------------------------
def _score_deterministic(question: InterviewQuestion, answer_text: str) -> Tuple[float, List[str], List[str], List[str]]:
    answer_lower = answer_text.lower()
    key_points = question.key_points or []

    matched = [kp for kp in key_points if kp.lower() in answer_lower]
    missing = [kp for kp in key_points if kp not in matched]

    if key_points:
        score = round((len(matched) / len(key_points)) * 100, 1)
    else:
        # No key points authored for this question — fall back to a length
        # heuristic only, capped well below 100 since we have no way to
        # verify content quality without key points to check against.
        word_count = len(answer_text.split())
        score = min(60.0, round(word_count * 3, 1))

    word_count = len(answer_text.split())
    if word_count < SHORT_ANSWER_WORD_THRESHOLD:
        score = min(score, SHORT_ANSWER_SCORE_CAP)

    strengths = [f"Covered: {kp}" for kp in matched[:3]]
    if word_count >= 40:
        strengths.append("Answer is appropriately detailed.")

    improvements = [f"Consider mentioning: {kp}" for kp in missing[:3]]
    if word_count < SHORT_ANSWER_WORD_THRESHOLD:
        improvements.append("Your answer is quite short — expand with more detail and a concrete example.")

    return score, matched, strengths, improvements


def _llm_enhance_feedback(question_text: str, answer_text: str, matched: List[str], missing: List[str]) -> Optional[Tuple[List[str], List[str]]]:
    """Returns (strengths, improvements) rewritten more naturally, or None on
    any failure — caller keeps the deterministic bullets in that case."""
    if not settings.OPENAI_API_KEY:
        return None
    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You give short, encouraging interview feedback. You are given the question, the "
                            "candidate's answer, which expected key points were ALREADY DETECTED in their answer, "
                            "and which were NOT. Rewrite this into natural-sounding feedback. You must not invent "
                            "facts, claims, or key points beyond what's listed. Return ONLY valid JSON: "
                            '{"strengths": ["...", "..."], "improvements": ["...", "..."]} with at most 3 items each.'
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Question: {question_text}\nAnswer: {answer_text}\nDetected key points: {matched}\nMissing key points: {missing}",
                    },
                ],
                "max_tokens": 250,
                "temperature": 0.4,
            },
            timeout=8,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        parsed = json.loads(content)
        strengths = parsed.get("strengths") or []
        improvements = parsed.get("improvements") or []
        if not isinstance(strengths, list) or not isinstance(improvements, list):
            return None
        return strengths[:3], improvements[:3]
    except Exception:
        return None


def score_answer(question: InterviewQuestion, answer_text: str) -> dict:
    score, matched, strengths, improvements = _score_deterministic(question, answer_text)
    ai_used = False

    missing = [kp for kp in (question.key_points or []) if kp not in matched]
    enhanced = _llm_enhance_feedback(question.question_text, answer_text, matched, missing)
    if enhanced:
        strengths, improvements = enhanced
        ai_used = True

    return {
        "score_pct": score,
        "matched_key_points": matched,
        "strengths": strengths,
        "improvements": improvements,
        "ai_used": ai_used,
        "model_answer_notes": question.model_answer_notes,
    }


# ---------------------------------------------------------------------------
# Attempt lifecycle
# ---------------------------------------------------------------------------
def start_interview(db: Session, student_id: str, track_id: Optional[str] = None) -> Tuple[InterviewAttempt, InterviewQuestion, CareerTrack]:
    track = resolve_track(db, student_id, track_id)
    questions = _pick_questions(db, track.id)

    if len(questions) < MIN_QUESTIONS_TO_START:
        raise InterviewEngineError(
            f"Not enough interview questions seeded for {track.name} yet "
            f"({len(questions)} available, need at least {MIN_QUESTIONS_TO_START})."
        )

    attempt = InterviewAttempt(student_id=student_id, track_id=track.id, question_ids=[q.id for q in questions])
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt, questions[0], track


def get_attempt(db: Session, attempt_id: str, student_id: str) -> InterviewAttempt:
    attempt = db.query(InterviewAttempt).filter(InterviewAttempt.id == attempt_id, InterviewAttempt.student_id == student_id).first()
    if not attempt:
        raise InterviewEngineError("Interview attempt not found.")
    return attempt


def _answered_count(db: Session, attempt_id: str) -> int:
    return db.query(InterviewAnswer).filter(InterviewAnswer.attempt_id == attempt_id).count()


def current_question(db: Session, attempt: InterviewAttempt) -> Optional[dict]:
    answered = _answered_count(db, attempt.id)
    total = len(attempt.question_ids)
    if answered >= total:
        return None
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == attempt.question_ids[answered]).first()
    return question_out(question, answered + 1, total)


def submit_answer(db: Session, attempt: InterviewAttempt, question_id: str, answer_text: str) -> dict:
    if attempt.status != InterviewAttemptStatus.in_progress:
        raise InterviewEngineError(f"This interview is already {attempt.status.value}.")

    answer_text = (answer_text or "").strip()
    if len(answer_text) < 3:
        raise InterviewEngineError("Type an answer before submitting.")

    total = len(attempt.question_ids)
    answered = _answered_count(db, attempt.id)
    if answered >= total:
        raise InterviewEngineError("All questions in this interview have already been answered.")

    expected_question_id = attempt.question_ids[answered]
    if question_id != expected_question_id:
        raise InterviewEngineError("Questions must be answered in order.")

    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == question_id).first()
    if not question:
        raise InterviewEngineError("Question not found.")

    result = score_answer(question, answer_text)
    db.add(
        InterviewAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            answer_text=answer_text,
            score_pct=result["score_pct"],
            matched_key_points=result["matched_key_points"],
            strengths=result["strengths"],
            improvements=result["improvements"],
            ai_used=result["ai_used"],
        )
    )
    db.commit()

    answered_so_far = answered + 1
    is_complete = answered_so_far >= total
    next_q = None
    if not is_complete:
        next_question = db.query(InterviewQuestion).filter(InterviewQuestion.id == attempt.question_ids[answered_so_far]).first()
        next_q = question_out(next_question, answered_so_far + 1, total)

    return {
        "score_pct": result["score_pct"],
        "strengths": result["strengths"],
        "improvements": result["improvements"],
        "model_answer_notes": result["model_answer_notes"],
        "ai_used": result["ai_used"],
        "answered_so_far": answered_so_far,
        "total_questions": total,
        "next_question": next_q,
        "is_complete": is_complete,
    }


def _readiness_label(pct: float) -> str:
    if pct >= 67:
        return "Interview Ready"
    if pct >= 50:
        return "Developing"
    if pct >= 30:
        return "Needs Improvement"
    return "Starting"


def finish_interview(db: Session, attempt: InterviewAttempt) -> dict:
    total = len(attempt.question_ids)

    if attempt.status == InterviewAttemptStatus.completed:
        return _result_dict(db, attempt, total)

    answered = _answered_count(db, attempt.id)
    if answered < total:
        raise InterviewEngineError(f"Answer all {total} questions before finishing ({answered}/{total} done).")

    answers = db.query(InterviewAnswer).filter(InterviewAnswer.attempt_id == attempt.id).all()
    overall = round(sum(a.score_pct for a in answers) / len(answers), 1) if answers else 0.0

    attempt.overall_score_pct = overall
    attempt.status = InterviewAttemptStatus.completed
    attempt.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(attempt)

    return _result_dict(db, attempt, total)


def _result_dict(db: Session, attempt: InterviewAttempt, total: int) -> dict:
    answers = (
        db.query(InterviewAnswer)
        .filter(InterviewAnswer.attempt_id == attempt.id)
        .order_by(InterviewAnswer.answered_at)
        .all()
    )
    breakdown = []
    for a in answers:
        q = db.query(InterviewQuestion).filter(InterviewQuestion.id == a.question_id).first()
        breakdown.append(
            {
                "question_text": q.question_text if q else "",
                "category": q.category.value if q else "technical",
                "score_pct": a.score_pct,
                "strengths": a.strengths,
                "improvements": a.improvements,
            }
        )
    overall = attempt.overall_score_pct or 0.0
    return {
        "attempt_id": attempt.id,
        "overall_score_pct": overall,
        "readiness_label": _readiness_label(overall),
        "total_questions": total,
        "breakdown": breakdown,
    }


def history_for_student(db: Session, student_id: str, limit: int = 20) -> List[InterviewAttempt]:
    return (
        db.query(InterviewAttempt)
        .filter(InterviewAttempt.student_id == student_id, InterviewAttempt.status == InterviewAttemptStatus.completed)
        .order_by(InterviewAttempt.completed_at.desc())
        .limit(limit)
        .all()
    )


def current_readiness(db: Session, student_id: str) -> dict:
    """Interview Readiness = average of the last 3 completed attempts, so a
    single bad or lucky run doesn't swing it wildly — same philosophy as the
    challenge engine's mastery-gain smoothing."""
    recent = history_for_student(db, student_id, limit=3)
    if not recent:
        return {"readiness_pct": None, "based_on_attempts": 0, "note": "No completed mock interviews yet."}
    pct = round(sum(a.overall_score_pct for a in recent) / len(recent), 1)
    return {"readiness_pct": pct, "based_on_attempts": len(recent), "note": None}
