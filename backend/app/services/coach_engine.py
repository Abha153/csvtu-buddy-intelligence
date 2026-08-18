"""
AI Academic Coach.

Pitch deck spec: "syllabus + previous-year-paper pattern analysis → weekly
'study this first' list; backlog-risk flags."

Ranking logic (fully functional with zero external dependencies):
  weighted_score = topic.pyq_frequency * (1 + subject_risk_score / 100)

  This naturally pulls topics from subjects the Academic Risk Predictor has
  flagged as risky higher up the list — implementing the "backlog-risk
  flags" requirement without needing a second, separate system.

Optional LLM hook:
  If OPENAI_API_KEY is set, `_llm_enhance_reason` asks a language model to
  turn the raw ranking signal into a friendlier one-line explanation for
  each topic. If the key is missing or the call fails for any reason
  (network, quota, timeout), the rules-based reason string is used instead
  — the feature never breaks the app and needs no configuration to work.
"""
from datetime import date, timedelta
from typing import List, Optional

import requests
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Enrollment, RiskSnapshot, StudyPlanItem, Subject


def _current_week_start() -> date:
    today = date.today()
    return today - timedelta(days=today.weekday())  # Monday of this week


def _latest_risk_score(db: Session, student_id: str, subject_id: str) -> float:
    snapshot = (
        db.query(RiskSnapshot)
        .filter(RiskSnapshot.student_id == student_id, RiskSnapshot.subject_id == subject_id)
        .order_by(RiskSnapshot.computed_at.desc())
        .first()
    )
    return snapshot.risk_score if snapshot else 0.0


def _llm_enhance_reason(topic: str, subject_name: str, pyq_frequency: int, risk_score: float) -> Optional[str]:
    """Best-effort LLM call. Returns None on any failure so the caller falls back cleanly."""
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
                        "role": "user",
                        "content": (
                            f"In under 15 words, explain to a student why they should study "
                            f"'{topic}' this week for {subject_name}. It appeared in "
                            f"{pyq_frequency} previous-year papers and the subject risk score is "
                            f"{risk_score}/100. Be direct and motivating, no preamble."
                        ),
                    }
                ],
                "max_tokens": 40,
            },
            timeout=8,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def generate_weekly_plan(
    db: Session,
    student_id: str,
    subject_ids: Optional[List[str]] = None,
    items_per_subject: int = 3,
) -> List[StudyPlanItem]:
    week_start = _current_week_start()

    # Regenerating for the same week replaces the previous plan (idempotent).
    db.query(StudyPlanItem).filter(
        StudyPlanItem.student_id == student_id, StudyPlanItem.week_start_date == week_start
    ).delete()

    query = db.query(Enrollment).filter(Enrollment.student_id == student_id)
    if subject_ids:
        query = query.filter(Enrollment.subject_id.in_(subject_ids))
    enrollments = query.all()

    candidates = []  # (weighted_score, subject, topic_dict, risk_score)
    for enrollment in enrollments:
        subject: Subject = enrollment.subject
        risk_score = _latest_risk_score(db, student_id, subject.id)
        topics = subject.syllabus_topics or []
        # Rank this subject's own topics, keep the top N to guarantee every
        # enrolled subject is represented in the final weekly list.
        ranked = sorted(topics, key=lambda t: t.get("pyq_frequency", 0), reverse=True)[:items_per_subject]
        for t in ranked:
            weighted_score = t.get("pyq_frequency", 0) * (1 + risk_score / 100)
            candidates.append((weighted_score, subject, t, risk_score))

    candidates.sort(key=lambda c: c[0], reverse=True)

    items = []
    for rank, (score, subject, topic, risk_score) in enumerate(candidates, start=1):
        reason = f"Appeared in {topic.get('pyq_frequency', 0)} previous-year papers"
        if risk_score >= 65:
            reason += " · subject flagged high backlog risk"
        elif risk_score >= 35:
            reason += " · subject trending at-risk"

        enhanced = _llm_enhance_reason(topic.get("topic", ""), subject.name, topic.get("pyq_frequency", 0), risk_score)
        final_reason = enhanced or reason

        item = StudyPlanItem(
            student_id=student_id,
            subject_id=subject.id,
            week_start_date=week_start,
            topic=topic.get("topic", "Untitled topic"),
            priority_rank=rank,
            reason=final_reason,
            is_completed=False,
        )
        db.add(item)
        items.append(item)

    db.commit()
    for i in items:
        db.refresh(i)
    return items
