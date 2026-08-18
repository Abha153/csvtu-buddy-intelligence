"""
Academic Risk Predictor.

Pitch deck spec: "Combines attendance + marks + assignments → early
'at-risk subject' warning." The Feasibility slide is explicit that the MVP
should use a "rules-based attendance engine" with "ML layer added
incrementally" — so this module implements a transparent, explainable
weighted-deficiency formula rather than a black-box model.

Upgrading to real ML later (documented, not required for the MVP to work):
  1. Log each RiskSnapshot's `factors` plus an outcome label (e.g. did the
     student end up failing/backlog the subject) over a semester or two.
  2. Train a scikit-learn classifier (e.g. LogisticRegression or
     GradientBoostingClassifier) on (attendance_pct, marks_avg,
     assignment_completion) -> outcome.
  3. Replace the body of `compute_risk_for_subject` with
     `model.predict_proba(...)`, keeping the same return shape so no
     caller (routers, frontend) needs to change.
"""
from typing import List

from sqlalchemy.orm import Session

from app.models import (
    AssignmentSubmission,
    AttendanceRecord,
    AttendanceStatus,
    Enrollment,
    Mark,
    RiskLevel,
    RiskSnapshot,
    Subject,
)
from app.services.attendance_engine import compute_subject_summary

# Weights must sum to 1.0
WEIGHT_ATTENDANCE = 0.4
WEIGHT_MARKS = 0.4
WEIGHT_ASSIGNMENTS = 0.2


def _risk_level(score: float) -> RiskLevel:
    if score >= 65:
        return RiskLevel.high
    if score >= 35:
        return RiskLevel.medium
    return RiskLevel.low


def compute_risk_for_subject(db: Session, student_id: str, subject_id: str) -> dict:
    # --- Attendance component ---
    records = (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.student_id == student_id, AttendanceRecord.subject_id == subject_id)
        .all()
    )
    attendance_summary = compute_subject_summary(records)
    attendance_pct = attendance_summary["percentage"]
    attendance_deficiency = max(0.0, 100 - attendance_pct)

    # --- Marks component ---
    marks = (
        db.query(Mark)
        .filter(Mark.student_id == student_id, Mark.subject_id == subject_id)
        .all()
    )
    if marks:
        marks_pct = sum((m.score / m.max_score) * 100 for m in marks) / len(marks)
    else:
        marks_pct = 100.0  # no data yet = no evidence of risk from marks
    marks_deficiency = max(0.0, 100 - marks_pct)

    # --- Assignment completion component ---
    submissions = (
        db.query(AssignmentSubmission)
        .join(AssignmentSubmission.assignment)
        .filter(
            AssignmentSubmission.student_id == student_id,
        )
        .all()
    )
    subject_submissions = [s for s in submissions if s.assignment.subject_id == subject_id]
    if subject_submissions:
        completion_rate = sum(1 for s in subject_submissions if s.is_submitted) / len(subject_submissions) * 100
    else:
        completion_rate = 100.0
    assignment_deficiency = max(0.0, 100 - completion_rate)

    risk_score = round(
        WEIGHT_ATTENDANCE * attendance_deficiency
        + WEIGHT_MARKS * marks_deficiency
        + WEIGHT_ASSIGNMENTS * assignment_deficiency,
        2,
    )
    risk_score = min(100.0, max(0.0, risk_score))

    factors = {
        "attendance_percentage": attendance_pct,
        "marks_average_percentage": round(marks_pct, 2),
        "assignment_completion_percentage": round(completion_rate, 2),
        "weights": {
            "attendance": WEIGHT_ATTENDANCE,
            "marks": WEIGHT_MARKS,
            "assignments": WEIGHT_ASSIGNMENTS,
        },
    }

    return {
        "risk_score": risk_score,
        "risk_level": _risk_level(risk_score),
        "factors": factors,
    }


def compute_and_store_risk_for_student(db: Session, student_id: str) -> List[RiskSnapshot]:
    """Recompute risk for every subject the student is enrolled in and persist a snapshot for each."""
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student_id).all()
    snapshots = []
    for enrollment in enrollments:
        result = compute_risk_for_subject(db, student_id, enrollment.subject_id)
        snapshot = RiskSnapshot(
            student_id=student_id,
            subject_id=enrollment.subject_id,
            risk_score=result["risk_score"],
            risk_level=result["risk_level"],
            factors=result["factors"],
        )
        db.add(snapshot)
        snapshots.append(snapshot)
    db.commit()
    for s in snapshots:
        db.refresh(s)
    return snapshots
