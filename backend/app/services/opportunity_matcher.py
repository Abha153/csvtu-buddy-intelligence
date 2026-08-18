"""
Opportunity Radar.

Pitch deck spec: "Filters internships/hackathons/scholarships → Personalized
match %." Eligibility (branch + semester) is a hard filter; skill overlap
with the opportunity's required_skills drives the match percentage shown
to the student.
"""
from datetime import date
from typing import List

from sqlalchemy.orm import Session

from app.models import Opportunity


def compute_match_percentage(opportunity: Opportunity, student_skills: List[str]) -> float:
    if not opportunity.required_skills:
        return 100.0
    student_set = {s.strip().lower() for s in student_skills}
    required_set = {s.strip().lower() for s in opportunity.required_skills}
    matched = student_set & required_set
    return round(len(matched) / len(required_set) * 100, 2)


def get_matched_opportunities(db: Session, branch: str, semester: int, skills: List[str]) -> List[dict]:
    opportunities = (
        db.query(Opportunity)
        .filter(Opportunity.semester_min <= semester, Opportunity.semester_max >= semester)
        .order_by(Opportunity.created_at.desc())
        .all()
    )

    eligible = [
        o
        for o in opportunities
        if (not o.deadline or o.deadline >= date.today())
        and (not o.branch_tags or branch in o.branch_tags)
    ]

    results = [
        {"opportunity": o, "match_percentage": compute_match_percentage(o, skills)} for o in eligible
    ]
    results.sort(key=lambda r: r["match_percentage"], reverse=True)
    return results
