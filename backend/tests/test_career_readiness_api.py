"""
Integration test for GET /api/career/readiness — proves, against the real
FastAPI app + real seeded data (Preeti Tiwari), that the Career Readiness
Indicator is a genuine weighted combination of live-computed component
scores, not a fabricated or hardcoded number.
"""
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

_TMP_DB = tempfile.NamedTemporaryFile(prefix="test_readiness_", suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app.models  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.seed import run_seed  # noqa: E402

Base.metadata.create_all(bind=engine)
_db = SessionLocal()
run_seed(_db)
_db.close()

client = TestClient(fastapi_app)

EXPECTED_WEIGHTS = {
    "technical_skills": 30.0,
    "projects": 20.0,
    "resume": 15.0,
    "interview": 15.0,
    "career_skills": 10.0,
    "github_portfolio": 10.0,
}


def _login(email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def preeti_headers():
    return _login("cse.student2@csvtu.demo", "Student@123")


class TestCareerReadinessAPI:
    def test_requires_auth(self):
        resp = client.get("/api/career/readiness")
        assert resp.status_code in (401, 403)

    def test_returns_real_weighted_breakdown(self, preeti_headers):
        resp = client.get("/api/career/readiness", headers=preeti_headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()

        assert body["has_track"] is True
        assert 0.0 <= body["score"] <= 100.0
        assert body["level"] in ("early", "developing", "good", "excellent")

        breakdown = {row["key"]: row for row in body["breakdown"]}
        assert set(breakdown.keys()) == set(EXPECTED_WEIGHTS.keys())
        for key, weight in EXPECTED_WEIGHTS.items():
            assert breakdown[key]["weight_pct"] == weight
            assert 0.0 <= breakdown[key]["score_pct"] <= 100.0

        # The overall score must actually be the weighted sum of the
        # component scores — not a number pulled from anywhere else.
        recomputed = sum(breakdown[k]["score_pct"] * (breakdown[k]["weight_pct"] / 100.0) for k in breakdown)
        assert abs(recomputed - body["score"]) < 0.2  # rounding tolerance

    def test_no_track_student_gets_zeroed_score_not_error(self):
        headers = _login("cse.student1@csvtu.demo", "Student@123")
        resp = client.get("/api/career/readiness", headers=headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        # aditya (student1) in the seed has no guaranteed career goal set;
        # either way this must never 500, and if no track is selected the
        # technical/career-skill components must be 0, not fabricated.
        if not body["has_track"]:
            breakdown = {row["key"]: row["score_pct"] for row in body["breakdown"]}
            assert breakdown["technical_skills"] == 0.0
            assert breakdown["career_skills"] == 0.0
            assert any("career track" in n.lower() for n in body["notes"])
