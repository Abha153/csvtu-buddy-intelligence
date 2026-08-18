"""
15-Minute Skill Challenge engine.

This is the real implementation behind what used to be a single flat
"+12% on click" call (see skill_graph_engine.log_practice_session, which is
left in place for backward compatibility but is now the fallback, not the
feature). The flow:

    start_challenge()   -> pick a target skill node + 10 questions from its
                            bank, create a ChallengeAttempt, return Q1
    submit_answer()     -> grade one answer server-side (client never sees
                            correct_option), return feedback + next question
    finish_challenge()  -> once all 10 are answered, score the attempt,
                            award XP, and apply a *performance-weighted*
                            proficiency gain (not a flat bump — a 3/10 run
                            earns much less mastery than a 10/10 run)

Design choices worth calling out:
  - Mastery gain scales with score_fraction and is floored at 0: a bad
    quiz never *reduces* proficiency, it just earns less. This mirrors the
    "Week 1 28% -> Week 4 51%" gradual-mastery framing rather than letting
    proficiency swing on a single lucky/unlucky 10-question run.
  - Question order is locked into ChallengeAttempt.question_ids at start
    time, and submit_answer() enforces answering in that order — a student
    can't skip ahead or resubmit an earlier question.
  - Everything here is deterministic arithmetic, consistent with
    skill_graph_engine's "no LLM decides your proficiency number" principle.
"""
import random
from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models import (
    CareerTrack,
    ChallengeAnswer,
    ChallengeAttempt,
    ChallengeStatus,
    QuizQuestion,
    SkillNode,
    StudentProfile,
    StudentSkillProficiency,
)
from app.services import skill_graph_engine as sge

QUESTIONS_PER_CHALLENGE = 10
MIN_QUESTIONS_TO_START = 3  # allow smaller question banks during early content rollout (seed data ships 3/leaf)
TIME_LIMIT_SECONDS = 15 * 60

XP_PER_CORRECT = 8
XP_PERFECT_BONUS = 20

MAX_MASTERY_GAIN = 16.0  # awarded only for a perfect 10/10 run


class ChallengeEngineError(ValueError):
    """Raised for any user-correctable problem (bad node, out-of-order answer,
    not enough questions, etc). Routers translate this into an HTTP 400."""


# ---------------------------------------------------------------------------
# Target-node resolution
# ---------------------------------------------------------------------------
def resolve_target_node(
    db: Session,
    student_id: str,
    track_id: Optional[str] = None,
    node_id: Optional[str] = None,
) -> SkillNode:
    """
    Figures out which skill node this challenge should be about:
      1. Explicit node_id wins if given (must be a real, non-role leaf/category node).
      2. Otherwise, explicit track_id -> use that track's Next Best Action.
      3. Otherwise, fall back to the student's selected career_goal_track_id.
    """
    if node_id:
        node = db.query(SkillNode).filter(SkillNode.id == node_id).first()
        if not node:
            raise ChallengeEngineError("Skill node not found.")
        if node.is_role:
            raise ChallengeEngineError("Role nodes don't have their own questions — pick a specific skill.")
        return node

    if not track_id:
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
        if not profile or not profile.career_goal_track_id:
            raise ChallengeEngineError(
                "No career track selected. Pass a track_id, a node_id, or select a career via POST /api/career/goal."
            )
        track_id = profile.career_goal_track_id

    nba = sge.pick_next_best_action(db, track_id, student_id)
    if not nba:
        raise ChallengeEngineError("Every skill in this track is already at or above its required level — nothing to challenge.")

    node = db.query(SkillNode).filter(SkillNode.id == nba["node_id"]).first()
    if not node:
        raise ChallengeEngineError("Skill node not found.")
    return node


# ---------------------------------------------------------------------------
# Question selection
# ---------------------------------------------------------------------------
def _pick_questions(db: Session, node_id: str, count: int = QUESTIONS_PER_CHALLENGE) -> List[QuizQuestion]:
    pool = (
        db.query(QuizQuestion)
        .filter(QuizQuestion.node_id == node_id, QuizQuestion.is_active == True)  # noqa: E712
        .all()
    )
    random.shuffle(pool)
    return pool[:count]


def question_out(question: QuizQuestion, index: int, total: int) -> dict:
    """Student-facing shape — correct_option and explanation are withheld."""
    return {
        "question_id": question.id,
        "index": index,
        "total": total,
        "question_text": question.question_text,
        "option_a": question.option_a,
        "option_b": question.option_b,
        "option_c": question.option_c,
        "option_d": question.option_d,
    }


# ---------------------------------------------------------------------------
# Attempt lifecycle
# ---------------------------------------------------------------------------
def start_challenge(
    db: Session,
    student_id: str,
    track_id: Optional[str] = None,
    node_id: Optional[str] = None,
) -> Tuple[ChallengeAttempt, QuizQuestion, SkillNode, CareerTrack]:
    node = resolve_target_node(db, student_id, track_id=track_id, node_id=node_id)
    questions = _pick_questions(db, node.id)

    if len(questions) < MIN_QUESTIONS_TO_START:
        raise ChallengeEngineError(
            f"Not enough questions seeded for '{node.name}' yet "
            f"({len(questions)} available, need at least {MIN_QUESTIONS_TO_START})."
        )

    track = db.query(CareerTrack).filter(CareerTrack.id == node.track_id).first()

    prof_row = (
        db.query(StudentSkillProficiency)
        .filter(StudentSkillProficiency.student_id == student_id, StudentSkillProficiency.node_id == node.id)
        .first()
    )
    proficiency_before = prof_row.proficiency_pct if prof_row else 0.0

    attempt = ChallengeAttempt(
        student_id=student_id,
        node_id=node.id,
        track_id=node.track_id,
        question_ids=[q.id for q in questions],
        proficiency_before=proficiency_before,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return attempt, questions[0], node, track


def get_attempt(db: Session, attempt_id: str, student_id: str) -> ChallengeAttempt:
    attempt = (
        db.query(ChallengeAttempt)
        .filter(ChallengeAttempt.id == attempt_id, ChallengeAttempt.student_id == student_id)
        .first()
    )
    if not attempt:
        raise ChallengeEngineError("Challenge attempt not found.")
    return attempt


def _answered_count(db: Session, attempt_id: str) -> int:
    return db.query(ChallengeAnswer).filter(ChallengeAnswer.attempt_id == attempt_id).count()


def current_question(db: Session, attempt: ChallengeAttempt) -> Optional[dict]:
    """The next unanswered question in this attempt, or None if it's fully answered."""
    answered = _answered_count(db, attempt.id)
    total = len(attempt.question_ids)
    if answered >= total:
        return None
    question = db.query(QuizQuestion).filter(QuizQuestion.id == attempt.question_ids[answered]).first()
    return question_out(question, answered + 1, total)


def submit_answer(db: Session, attempt: ChallengeAttempt, question_id: str, selected_option: str) -> dict:
    if attempt.status != ChallengeStatus.in_progress:
        raise ChallengeEngineError(f"This challenge is already {attempt.status.value}.")

    selected_option = selected_option.strip().upper()
    if selected_option not in ("A", "B", "C", "D"):
        raise ChallengeEngineError("selected_option must be one of A, B, C, D.")

    total = len(attempt.question_ids)
    answered = _answered_count(db, attempt.id)
    if answered >= total:
        raise ChallengeEngineError("All questions in this challenge have already been answered.")

    expected_question_id = attempt.question_ids[answered]
    if question_id != expected_question_id:
        raise ChallengeEngineError("Questions must be answered in order — this isn't the current question.")

    question = db.query(QuizQuestion).filter(QuizQuestion.id == question_id).first()
    if not question:
        raise ChallengeEngineError("Question not found.")

    is_correct = selected_option == question.correct_option
    db.add(
        ChallengeAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            selected_option=selected_option,
            is_correct=is_correct,
        )
    )
    if is_correct:
        attempt.correct_count += 1
    db.commit()

    answered_so_far = answered + 1
    next_q = None
    is_complete = answered_so_far >= total
    if not is_complete:
        next_question = db.query(QuizQuestion).filter(QuizQuestion.id == attempt.question_ids[answered_so_far]).first()
        next_q = question_out(next_question, answered_so_far + 1, total)

    return {
        "is_correct": is_correct,
        "correct_option": question.correct_option,
        "explanation": question.explanation,
        "correct_count_so_far": attempt.correct_count,
        "answered_so_far": answered_so_far,
        "total_questions": total,
        "next_question": next_q,
        "is_complete": is_complete,
    }


def finish_challenge(db: Session, attempt: ChallengeAttempt) -> dict:
    total = len(attempt.question_ids)

    if attempt.status == ChallengeStatus.completed:
        # Idempotent: return the already-computed result instead of re-scoring.
        node = db.query(SkillNode).filter(SkillNode.id == attempt.node_id).first()
        nba = _next_best_action_for_student(db, attempt.student_id, attempt.track_id)
        return _result_dict(attempt, node, total, nba)

    answered = _answered_count(db, attempt.id)
    if answered < total:
        raise ChallengeEngineError(f"Answer all {total} questions before finishing ({answered}/{total} done).")

    score_fraction = attempt.correct_count / total if total else 0.0
    xp = XP_PER_CORRECT * attempt.correct_count
    if attempt.correct_count == total:
        xp += XP_PERFECT_BONUS

    mastery_gain = round(MAX_MASTERY_GAIN * score_fraction, 1)

    prof_row = (
        db.query(StudentSkillProficiency)
        .filter(
            StudentSkillProficiency.student_id == attempt.student_id,
            StudentSkillProficiency.node_id == attempt.node_id,
        )
        .first()
    )
    if not prof_row:
        prof_row = StudentSkillProficiency(student_id=attempt.student_id, node_id=attempt.node_id, proficiency_pct=0.0)
        db.add(prof_row)

    prof_row.proficiency_pct = min(100.0, prof_row.proficiency_pct + mastery_gain)

    attempt.xp_earned = xp
    attempt.proficiency_after = prof_row.proficiency_pct
    attempt.status = ChallengeStatus.completed
    attempt.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(attempt)

    node = db.query(SkillNode).filter(SkillNode.id == attempt.node_id).first()
    nba = _next_best_action_for_student(db, attempt.student_id, attempt.track_id)
    return _result_dict(attempt, node, total, nba)


def _next_best_action_for_student(db: Session, student_id: str, track_id: str) -> Optional[dict]:
    return sge.pick_next_best_action(db, track_id, student_id)


def _result_dict(attempt: ChallengeAttempt, node: SkillNode, total: int, nba: Optional[dict]) -> dict:
    return {
        "attempt_id": attempt.id,
        "node_id": attempt.node_id,
        "node_name": node.name if node else "",
        "correct_count": attempt.correct_count,
        "total_questions": total,
        "score_pct": round((attempt.correct_count / total) * 100, 1) if total else 0.0,
        "xp_earned": attempt.xp_earned,
        "proficiency_before": round(attempt.proficiency_before or 0.0, 1),
        "proficiency_after": round(attempt.proficiency_after or 0.0, 1),
        "mastery_gain": round((attempt.proficiency_after or 0.0) - (attempt.proficiency_before or 0.0), 1),
        "next_best_action": nba,
    }


def abandon_stale_attempt(db: Session, attempt: ChallengeAttempt) -> None:
    """Optional housekeeping hook — mark an attempt abandoned (e.g. from a
    scheduled cleanup job or when the student explicitly starts a fresh
    challenge on the same node while one is already in progress)."""
    if attempt.status == ChallengeStatus.in_progress:
        attempt.status = ChallengeStatus.abandoned
        db.commit()


def history_for_student(db: Session, student_id: str, limit: int = 20) -> List[ChallengeAttempt]:
    return (
        db.query(ChallengeAttempt)
        .filter(ChallengeAttempt.student_id == student_id, ChallengeAttempt.status == ChallengeStatus.completed)
        .order_by(ChallengeAttempt.completed_at.desc())
        .limit(limit)
        .all()
    )
