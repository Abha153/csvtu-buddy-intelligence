"""
Attendance Intelligence.

Pitch deck spec: "live %, subject-wise risk, classes-needed-to-recover,
safe-to-miss counter, shortage forecasting" with guidance like
"Attend next 14 classes".

All math lives here as pure functions so it's independently testable and
reusable from both the REST endpoint and (later) a scheduled job that
pre-computes shortage forecasts.
"""
import math
from typing import List

from sqlalchemy.orm import Session

from app.models import AttendanceRecord, AttendanceStatus, Enrollment, Subject

REQUIRED_PERCENTAGE = 75.0  # CSVTU-style minimum attendance requirement


def compute_subject_summary(records: List[AttendanceRecord], required_percentage: float = REQUIRED_PERCENTAGE) -> dict:
    total = len(records)
    attended = sum(1 for r in records if r.status == AttendanceStatus.present)
    percentage = round((attended / total) * 100, 2) if total else 0.0

    required_frac = required_percentage / 100

    # Classes needed to recover: smallest x such that
    # (attended + x) / (total + x) >= required_frac
    if total == 0:
        classes_needed = 0
    elif percentage >= required_percentage:
        classes_needed = 0
    else:
        numerator = required_frac * total - attended
        denominator = 1 - required_frac
        classes_needed = max(0, math.ceil(numerator / denominator)) if denominator > 0 else 0

    # Safe to miss: largest y such that attended / (total + y) >= required_frac
    if total == 0 or required_frac == 0:
        safe_to_miss = 0
    else:
        y = (attended / required_frac) - total
        safe_to_miss = max(0, math.floor(y))

    if percentage >= required_percentage:
        status = "safe"
    elif percentage >= required_percentage - 10:
        status = "warning"
    else:
        status = "critical"

    return {
        "total_classes": total,
        "attended": attended,
        "percentage": percentage,
        "required_percentage": required_percentage,
        "classes_needed_to_recover": classes_needed,
        "safe_to_miss": safe_to_miss,
        "status": status,
    }


def get_attendance_overview(db: Session, student_id: str) -> dict:
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student_id).all()
    subjects_summary = []
    total_attended = 0
    total_classes = 0

    for enrollment in enrollments:
        subject: Subject = enrollment.subject
        records = (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.student_id == student_id, AttendanceRecord.subject_id == subject.id)
            .all()
        )
        summary = compute_subject_summary(records)
        total_attended += summary["attended"]
        total_classes += summary["total_classes"]

        subjects_summary.append(
            {
                "subject_id": subject.id,
                "subject_name": subject.name,
                "subject_code": subject.code,
                **summary,
            }
        )

    overall_percentage = round((total_attended / total_classes) * 100, 2) if total_classes else 0.0

    return {"overall_percentage": overall_percentage, "subjects": subjects_summary}
