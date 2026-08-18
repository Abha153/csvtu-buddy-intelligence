"""
Resume Builder engine.

Two independent pieces:
  1. Plain CRUD over Resume + its four child tables (education, experience,
     projects, certifications) — get_or_create_resume() is the only entry
     point that matters here, everything else is straightforward.
  2. improve_wording() — the AI rewrite helper, built on the exact same
     optional-LLM pattern as coach_engine._llm_enhance_reason: if
     OPENAI_API_KEY isn't set, or the call fails for any reason, the
     original text comes back unchanged with ai_used=False. The feature
     never blocks resume editing and needs no configuration to work.

Hard rule baked into the prompt (per the product requirement): the model
must never invent technologies, metrics, achievements, users, or results
that aren't already in the student's own text. It may only rephrase what's
there — turn "Made a Python SOC project" into something that reads like a
resume line without adding a project it never had.
"""
from typing import List, Optional

import requests
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    Resume,
    ResumeCertification,
    ResumeEducation,
    ResumeExperience,
    ResumeProject,
    StudentProfile,
)

# ---------------------------------------------------------------------------
# Resume + children — get-or-create and lookups
# ---------------------------------------------------------------------------
def get_or_create_resume(db: Session, student_id: str) -> Resume:
    resume = db.query(Resume).filter(Resume.student_id == student_id).first()
    if not resume:
        resume = Resume(student_id=student_id)
        db.add(resume)
        db.commit()
        db.refresh(resume)
    return resume


def _owned_or_none(item, resume_id: str):
    if not item or item.resume_id != resume_id:
        return None
    return item


def get_education(db: Session, resume_id: str, education_id: str) -> Optional[ResumeEducation]:
    item = db.query(ResumeEducation).filter(ResumeEducation.id == education_id).first()
    return _owned_or_none(item, resume_id)


def get_experience(db: Session, resume_id: str, experience_id: str) -> Optional[ResumeExperience]:
    item = db.query(ResumeExperience).filter(ResumeExperience.id == experience_id).first()
    return _owned_or_none(item, resume_id)


def get_project(db: Session, resume_id: str, project_id: str) -> Optional[ResumeProject]:
    item = db.query(ResumeProject).filter(ResumeProject.id == project_id).first()
    return _owned_or_none(item, resume_id)


def get_certification(db: Session, resume_id: str, certification_id: str) -> Optional[ResumeCertification]:
    item = db.query(ResumeCertification).filter(ResumeCertification.id == certification_id).first()
    return _owned_or_none(item, resume_id)


# ---------------------------------------------------------------------------
# Completeness / readiness score
#
# Deliberately does NOT include an "Interview Readiness" row — there's no
# mock interview module in this app yet, and fabricating a score for a
# feature that doesn't exist would be misleading. Weights sum to 100.
# ---------------------------------------------------------------------------
_WEIGHTS = {
    "summary": 15,
    "education": 10,
    "skills": 20,
    "projects": 30,
    "experience": 10,
    "links": 15,
}


def _summary_score(resume: Resume) -> float:
    text = (resume.summary or "").strip()
    if len(text) >= 40:
        return 100.0
    if text:
        return 50.0
    return 0.0


def _education_score(resume: Resume) -> float:
    return 100.0 if len(resume.education) >= 1 else 0.0


def _skills_score(profile: Optional[StudentProfile]) -> float:
    count = len(profile.skills) if profile and profile.skills else 0
    return min(100.0, round((count / 6) * 100))


def _projects_score(resume: Resume) -> float:
    if not resume.projects:
        return 0.0
    points = 0
    for p in resume.projects:
        points += 40 if len(p.bullets or []) >= 2 else 20
    return min(100.0, float(points))


def _experience_score(resume: Resume) -> float:
    points = len(resume.experience) * 50 + len(resume.certifications) * 25
    return min(100.0, float(points))


def _links_score(resume: Resume) -> float:
    score = 0.0
    if resume.github_url:
        score += 60.0
    if resume.linkedin_url:
        score += 40.0
    return min(100.0, score)


def compute_resume_score(db: Session, student_id: str, resume: Resume) -> dict:
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()

    sections = {
        "summary": _summary_score(resume),
        "education": _education_score(resume),
        "skills": _skills_score(profile),
        "projects": _projects_score(resume),
        "experience": _experience_score(resume),
        "links": _links_score(resume),
    }
    overall = sum(sections[key] * (_WEIGHTS[key] / 100) for key in _WEIGHTS)

    return {
        "overall_pct": round(overall, 1),
        "sections": [{"key": key, "label": key.replace("_", " ").title(), "score_pct": round(val, 1), "weight_pct": _WEIGHTS[key]} for key, val in sections.items()],
    }


# ---------------------------------------------------------------------------
# AI wording improvement
# ---------------------------------------------------------------------------
_SYSTEM_RULE = (
    "You rewrite a single resume bullet or summary line to sound more professional, "
    "specific, and achievement-oriented, using strong action verbs. "
    "You must NEVER invent or add any technology, tool, metric, number, user count, "
    "outcome, result, or achievement that is not already present in the original text. "
    "If the original text is vague, make the wording sharper without adding new claims — "
    "do not fabricate specifics that aren't there. "
    "Return ONLY the rewritten line, with no quotes, preamble, or explanation."
)


def improve_wording(text: str, section_type: str = "bullet") -> dict:
    """
    Returns {"improved_text": str, "ai_used": bool, "note": Optional[str]}.
    Falls back to the original text (with a light trim/capitalize) whenever
    no API key is configured or the call fails for any reason.
    """
    cleaned = text.strip()
    fallback = {
        "improved_text": (cleaned[:1].upper() + cleaned[1:]) if cleaned else cleaned,
        "ai_used": False,
        "note": None,
    }

    if not cleaned:
        return fallback

    if not settings.OPENAI_API_KEY:
        fallback["note"] = "AI wording enhancement isn't configured — showing your original text, lightly cleaned up."
        return fallback

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": _SYSTEM_RULE},
                    {"role": "user", "content": f"Section type: {section_type}\nOriginal text: {cleaned}"},
                ],
                "max_tokens": 100,
                "temperature": 0.4,
            },
            timeout=8,
        )
        resp.raise_for_status()
        improved = resp.json()["choices"][0]["message"]["content"].strip().strip('"')
        if not improved:
            fallback["note"] = "AI returned an empty response — showing your original text."
            return fallback
        return {"improved_text": improved, "ai_used": True, "note": None}
    except Exception:
        fallback["note"] = "AI enhancement failed just now — showing your original text. Try again in a moment."
        return fallback


def bulk_improve(bullets: List[str], section_type: str = "bullet") -> List[dict]:
    return [improve_wording(b, section_type) for b in bullets]
