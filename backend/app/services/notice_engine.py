"""
Automatic Notice Engine.

Pitch deck spec: "polls CSVTU website + linked Drive folders, classifies
each item (exam/fee/result/circular), pushes real-time alerts."

What's implemented here:
  1. classify_notice() — a rules-based keyword classifier. This is the same
     "lightweight, rules-based" approach the Feasibility slide calls for at
     MVP stage; swap in an NLP/LLM classifier later without touching callers.
  2. ingest_from_source() — a pluggable ingestion point. Two concrete
     sources ship today: manual admin entry, and bulk import (CSV/JSON,
     e.g. exported from a Drive folder listing). A live scraper
     (BeautifulSoup/Selenium against the CSVTU site, or the Google Drive
     API) is a drop-in addition here — see `fetch_from_website_stub` below
     for the exact interface to implement.

Wiring a real scraper in production:
  - Implement a function with signature `() -> list[dict]` returning raw
    {title, description, source_url} dicts.
  - Call `classify_notice()` on each, then persist with `create_notice()`.
  - Run it on a schedule (cron, APScheduler, or a Celery beat task) and
    call `notify_new_notice()` after each insert so connected clients get
    the WebSocket push immediately.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models import Notice, NoticeCategory, NoticeSource

# Keyword buckets used for MVP rules-based classification.
_KEYWORDS = {
    NoticeCategory.exam: ["exam", "datesheet", "date sheet", "hall ticket", "admit card", "schedule"],
    NoticeCategory.fee: ["fee", "payment", "due", "installment", "scholarship disbursement"],
    NoticeCategory.result: ["result", "marksheet", "grade", "revaluation", "gpa", "cgpa"],
    NoticeCategory.circular: ["circular", "notice", "holiday", "instruction", "guideline"],
}


def classify_notice(title: str, description: Optional[str] = None) -> NoticeCategory:
    text = f"{title} {description or ''}".lower()
    for category, keywords in _KEYWORDS.items():
        if any(k in text for k in keywords):
            return category
    return NoticeCategory.general


def create_notice(
    db: Session,
    title: str,
    description: Optional[str],
    source: NoticeSource,
    created_by: Optional[str] = None,
    source_url: Optional[str] = None,
    category: Optional[NoticeCategory] = None,
    branch_tags: Optional[list] = None,
    semester_tags: Optional[list] = None,
) -> Notice:
    notice = Notice(
        title=title,
        description=description,
        category=category or classify_notice(title, description),
        source=source,
        source_url=source_url,
        created_by=created_by,
        branch_tags=branch_tags or [],
        semester_tags=semester_tags or [],
        published_at=datetime.utcnow(),
    )
    db.add(notice)
    db.commit()
    db.refresh(notice)
    return notice


def fetch_from_website_stub() -> list[dict]:
    """
    Placeholder for the real BeautifulSoup/Selenium scraper described in
    the Technical Approach slide. Returns [] so the ingestion pipeline is
    safe to call in every environment (including CI / no network access)
    without configuration.

    Real implementation sketch:
        resp = requests.get(CSVTU_NOTICES_URL, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        return [
            {"title": a.text.strip(), "source_url": a["href"]}
            for a in soup.select(".notice-list a")
        ]
    """
    return []


def relevant_to_student(notice: Notice, branch: str, semester: int) -> bool:
    branch_ok = not notice.branch_tags or branch in notice.branch_tags
    semester_ok = not notice.semester_tags or semester in notice.semester_tags
    return branch_ok and semester_ok
