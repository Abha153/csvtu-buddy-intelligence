"""
GitHub / Project Analyzer.

Calls the real GitHub REST API server-side (never proxied through the
frontend, token never leaves the backend). Every field in the response is
either:
  (a) a value GitHub's API actually returned, or
  (b) a deterministic score/recommendation computed from those real values,
      with the computation visible in this file — no hidden constants
      pulled from nowhere.

No persistence layer. Like jd_analyzer.py and the existing skill_gap
endpoint, this is computed fresh on every call — a GitHub repo's state
changes independently of anything in our database, so caching a stale
analysis would be more misleading than just re-fetching (repos are cheap
to re-analyze: 3-4 API calls, a few hundred ms). If usage patterns later
show people want a saved history, that's a real follow-up, not a needless
table added speculatively now.

Skill evidence, in priority order, all derived from real API data:
  1. Language statistics (GitHub's own per-language byte breakdown)
  2. Repository topics (tags the repo owner actually applied on GitHub)
  3. README text (actual decoded content)
  4. Repository description (actual text)
A SkillNode is only ever "detected" if the student's CURRENT SkillNode graph
(scoped to their selected CareerTrack — no duplicate taxonomy) contains a
node whose name appears in one of those four real sources.
"""
import base64
import re
from datetime import datetime, timezone
from typing import Optional

import requests

from app.core.config import settings
from app.models import CareerTrack, SkillNode, StudentProfile
from sqlalchemy.orm import Session

GITHUB_API = "https://api.github.com"
REQUEST_TIMEOUT = 8
_REPO_URL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/"
    r"([A-Za-z0-9_.-]+?)(?:\.git)?/?(?:$|[/?#])"
)


class GithubAnalyzerError(Exception):
    """Carries an HTTP-style status code so the router can map it directly."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _headers() -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "csvtu-buddy-github-analyzer",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return headers


def parse_repo_url(url: str) -> tuple[str, str]:
    url = (url or "").strip()
    if not url:
        raise GithubAnalyzerError("Paste a GitHub repository URL.", 400)
    match = _REPO_URL_RE.match(url)
    if not match:
        raise GithubAnalyzerError(
            "That doesn't look like a GitHub repository URL. Expected something like "
            "https://github.com/owner/repo-name.",
            400,
        )
    owner, repo = match.group(1), match.group(2)
    return owner, repo


def _get(path: str) -> requests.Response:
    try:
        resp = requests.get(f"{GITHUB_API}{path}", headers=_headers(), timeout=REQUEST_TIMEOUT)
    except requests.exceptions.Timeout:
        raise GithubAnalyzerError("GitHub didn't respond in time. Try again in a moment.", 504)
    except requests.exceptions.ConnectionError:
        raise GithubAnalyzerError("Couldn't reach GitHub right now. Try again in a moment.", 502)
    return resp


def _check_rate_limit(resp: requests.Response) -> None:
    if resp.status_code == 403 and resp.headers.get("X-RateLimit-Remaining") == "0":
        reset_ts = resp.headers.get("X-RateLimit-Reset")
        reset_note = ""
        if reset_ts:
            try:
                reset_dt = datetime.fromtimestamp(int(reset_ts), tz=timezone.utc)
                reset_note = f" Resets around {reset_dt.strftime('%H:%M UTC')}."
            except (ValueError, OSError):
                pass
        raise GithubAnalyzerError(
            f"GitHub API rate limit reached for this server.{reset_note} "
            f"{'Add a GITHUB_TOKEN to raise the limit.' if not settings.GITHUB_TOKEN else 'Try again after the reset.'}",
            429,
        )


def _fetch_repo(owner: str, repo: str) -> dict:
    resp = _get(f"/repos/{owner}/{repo}")
    _check_rate_limit(resp)
    if resp.status_code == 404:
        raise GithubAnalyzerError(
            f"'{owner}/{repo}' wasn't found on GitHub. It may not exist, may be private, "
            f"or the URL may have a typo — GitHub doesn't distinguish 'not found' from "
            f"'private' for unauthenticated requests.",
            404,
        )
    if resp.status_code == 403:
        raise GithubAnalyzerError("GitHub refused this request (possibly abuse-detection throttling). Try again shortly.", 403)
    if resp.status_code != 200:
        raise GithubAnalyzerError(f"GitHub API returned an unexpected status ({resp.status_code}). Try again later.", 502)
    try:
        return resp.json()
    except ValueError:
        raise GithubAnalyzerError("GitHub returned a response that couldn't be parsed.", 502)


def _fetch_languages(owner: str, repo: str) -> dict:
    resp = _get(f"/repos/{owner}/{repo}/languages")
    if resp.status_code != 200:
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}


def _fetch_topics(owner: str, repo: str) -> list:
    resp = _get(f"/repos/{owner}/{repo}/topics")
    if resp.status_code != 200:
        return []
    try:
        return resp.json().get("names", [])
    except ValueError:
        return []


def _fetch_readme_text(owner: str, repo: str) -> Optional[str]:
    resp = _get(f"/repos/{owner}/{repo}/readme")
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
        content = data.get("content", "")
        if data.get("encoding") == "base64" and content:
            return base64.b64decode(content).decode("utf-8", errors="replace")
    except (ValueError, Exception):
        return None
    return None


def _fetch_root_contents(owner: str, repo: str) -> Optional[list]:
    """Returns None if the call failed (so callers can distinguish "no manifest
    found" from "couldn't check") rather than an empty list either way."""
    resp = _get(f"/repos/{owner}/{repo}/contents")
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
        return data if isinstance(data, list) else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Scoring — every dimension traces back to a real signal above.
# ---------------------------------------------------------------------------
def _documentation_score(readme_text: Optional[str]) -> tuple[float, str]:
    if not readme_text:
        return 0.0, "No README found — add one describing what the project does, how to run it, and what you built."
    length = len(readme_text.strip())
    has_headers = len(re.findall(r"^#{1,3}\s", readme_text, re.MULTILINE)) >= 2
    has_code_block = "```" in readme_text

    if length < 200:
        return 30.0, "README exists but is very short — add setup instructions and a usage example."
    if length < 800:
        return 60.0, "README has some content — consider adding sections for setup, usage, and what you learned."
    if has_headers and has_code_block:
        return 100.0, "README is well-structured with sections and example code."
    if has_headers:
        return 90.0, "README is well-structured — a code/usage example would round it out."
    return 70.0, "README has good length but could use clearer section headers."


def _completeness_score(repo_json: dict, root_contents: Optional[list]) -> tuple[float, list]:
    notes = []
    points = 0.0

    if repo_json.get("description"):
        points += 20
    else:
        notes.append("No repository description set on GitHub — add a one-line summary.")

    if repo_json.get("license"):
        points += 20
    else:
        notes.append("No LICENSE file detected — add one so others know how they can use your code.")

    if repo_json.get("size", 0) > 0:
        points += 15

    if not repo_json.get("archived"):
        points += 15
    else:
        notes.append("This repository is archived on GitHub.")

    if root_contents is not None:
        names_lower = [item.get("name", "").lower() for item in root_contents]
        has_manifest = any(
            n in names_lower
            for n in ("requirements.txt", "package.json", "pyproject.toml", "pipfile", "go.mod", "pom.xml", "cargo.toml")
        )
        has_ci = ".github" in names_lower
        has_tests = any(n in ("tests", "test", "spec", "__tests__") for n in names_lower)
        if has_manifest:
            points += 15
        else:
            notes.append("No dependency manifest (requirements.txt / package.json / etc.) detected — add one so others can reproduce your setup.")
        if has_ci:
            points += 10
        if has_tests:
            points += 5
    # If we couldn't read root contents, we simply don't score or comment on
    # manifest/CI/tests — silence here, not a false "missing" claim.

    return min(100.0, points), notes


def _activity_score(pushed_at: Optional[str], archived: bool) -> tuple[float, str]:
    if not pushed_at:
        return 0.0, "No activity data available."
    try:
        pushed = datetime.strptime(pushed_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return 0.0, "Couldn't parse the last-activity date."
    days = (datetime.now(timezone.utc) - pushed).days
    if archived:
        return 20.0, f"Archived; last pushed {days} days ago."
    if days <= 30:
        return 100.0, f"Actively maintained — last push {days} days ago."
    if days <= 90:
        return 80.0, f"Recently active — last push {days} days ago."
    if days <= 180:
        return 60.0, f"Last push {days} days ago — a recent update would help."
    if days <= 365:
        return 40.0, f"Last push {days} days ago — consider a follow-up commit or README note on current status."
    return 20.0, f"Last push {days} days ago — this project looks dormant."


def _detect_skills(nodes: list, languages: dict, topics: list, readme_text: Optional[str], description: Optional[str]) -> list:
    total_bytes = sum(languages.values()) or 1
    languages_lower = {lang.lower(): bytes_ for lang, bytes_ in languages.items()}
    topics_lower = {t.lower() for t in topics}
    readme_lower = (readme_text or "").lower()
    description_lower = (description or "").lower()

    detected = []
    for node in nodes:
        name_lower = node.name.lower()
        evidence = None

        if name_lower in languages_lower:
            pct = round((languages_lower[name_lower] / total_bytes) * 100, 1)
            evidence = f"Detected from repository language statistics (~{pct}% of code)."
        elif name_lower in topics_lower or name_lower.replace(" ", "-") in topics_lower:
            evidence = "Repository topic tag on GitHub."
        elif re.search(r"(?<![a-z0-9])" + re.escape(name_lower) + r"(?![a-z0-9])", readme_lower):
            evidence = "Mentioned in the README."
        elif re.search(r"(?<![a-z0-9])" + re.escape(name_lower) + r"(?![a-z0-9])", description_lower):
            evidence = "Mentioned in the repository description."

        if evidence:
            detected.append({"node_id": node.id, "name": node.name, "category": node.category, "evidence": evidence})
    return detected


def analyze_repo(db: Session, student_id: str, repo_url: str) -> dict:
    owner, repo = parse_repo_url(repo_url)
    repo_json = _fetch_repo(owner, repo)
    languages = _fetch_languages(owner, repo)
    topics = _fetch_topics(owner, repo)
    readme_text = _fetch_readme_text(owner, repo)
    root_contents = _fetch_root_contents(owner, repo)

    total_bytes = sum(languages.values()) or 1
    language_breakdown = [
        {"language": lang, "pct": round((b / total_bytes) * 100, 1)} for lang, b in sorted(languages.items(), key=lambda kv: -kv[1])
    ]

    doc_score, doc_note = _documentation_score(readme_text)
    completeness_score, completeness_notes = _completeness_score(repo_json, root_contents)
    activity_score, activity_note = _activity_score(repo_json.get("pushed_at"), repo_json.get("archived", False))

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == student_id).first()
    track = None
    detected_skills: list = []
    missing_recommended: list = []
    career_alignment_score = None
    career_note = None

    if profile and profile.career_goal_track_id:
        track = db.query(CareerTrack).filter(CareerTrack.id == profile.career_goal_track_id).first()

    if track:
        nodes = db.query(SkillNode).filter(SkillNode.track_id == track.id, SkillNode.is_role == False).all()  # noqa: E712
        detected_skills = _detect_skills(nodes, languages, topics, readme_text, repo_json.get("description"))
        detected_ids = {d["node_id"] for d in detected_skills}
        gaps = [n for n in nodes if n.id not in detected_ids]
        gaps.sort(key=lambda n: -n.required_level)
        missing_recommended = [{"node_id": n.id, "name": n.name, "category": n.category} for n in gaps[:5]]
        # 5 pieces of independent evidence is treated as "strong alignment" —
        # documented denominator, not a magic number buried in the response.
        career_alignment_score = min(100.0, round((len(detected_skills) / 5) * 100, 1))
    else:
        career_note = "Select a career track (Career Hub) to see how this project aligns with it."

    if career_alignment_score is not None:
        overall = round(doc_score * 0.20 + completeness_score * 0.20 + activity_score * 0.15 + career_alignment_score * 0.45, 1)
    else:
        overall = round(doc_score * 0.35 + completeness_score * 0.35 + activity_score * 0.30, 1)

    recommendations = [doc_note] + completeness_notes + [activity_note]
    if track and missing_recommended:
        names = ", ".join(g["name"] for g in missing_recommended[:3])
        recommendations.append(f"To strengthen alignment with {track.name}, consider a project component demonstrating: {names}.")
    if career_note:
        recommendations.append(career_note)

    return {
        "repo_full_name": repo_json.get("full_name", f"{owner}/{repo}"),
        "description": repo_json.get("description"),
        "primary_language": repo_json.get("language"),
        "languages": language_breakdown,
        "topics": topics,
        "stars": repo_json.get("stargazers_count", 0),
        "is_archived": repo_json.get("archived", False),
        "is_fork": repo_json.get("fork", False),
        "last_pushed_at": repo_json.get("pushed_at"),
        "license": (repo_json.get("license") or {}).get("spdx_id"),
        "html_url": repo_json.get("html_url"),
        "scores": {
            "documentation": doc_score,
            "completeness": completeness_score,
            "activity": activity_score,
            "career_alignment": career_alignment_score,
            "overall": overall,
        },
        "track_name": track.name if track else None,
        "detected_skills": detected_skills,
        "missing_recommended_skills": missing_recommended,
        "recommendations": [r for r in recommendations if r],
    }
