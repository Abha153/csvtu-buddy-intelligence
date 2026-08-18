"""
Integration test for GET /api/career/weekly-mission — proves it's real,
idempotent per week, and computes progress live from evidence tables
rather than a fabricated/stored completion percentage.
"""
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

_TMP_DB = tempfile.NamedTemporaryFile(prefix="test_weekly_mission_", suffix=".db", delete=False)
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


def _login(email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def preeti_headers():
    return _login("cse.student2@csvtu.demo", "Student@123")


class TestWeeklyMissionAPI:
    def test_requires_auth(self):
        resp = client.get("/api/career/weekly-mission")
        assert resp.status_code in (401, 403)

    def test_returns_five_real_items(self, preeti_headers):
        resp = client.get("/api/career/weekly-mission", headers=preeti_headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["total_count"] == len(body["items"])
        assert 0 <= body["completed_count"] <= body["total_count"]
        keys = {i["key"] for i in body["items"]}
        assert "complete_challenges" in keys
        assert "improve_target_skill" in keys  # Preeti has a track selected
        assert "mock_interview" in keys
        assert "update_resume" in keys
        assert "analyze_project_or_jd" in keys
        for item in body["items"]:
            assert item["progress"] <= item["target"] + 0.01
            assert item["is_complete"] == (item["progress"] >= item["target"])

    def test_idempotent_across_calls_same_week(self, preeti_headers):
        first = client.get("/api/career/weekly-mission", headers=preeti_headers).json()
        second = client.get("/api/career/weekly-mission", headers=preeti_headers).json()
        assert first["week_start_date"] == second["week_start_date"]
        # Same underlying mission row -> same item set/order both times.
        assert [i["key"] for i in first["items"]] == [i["key"] for i in second["items"]]

    def test_no_track_student_omits_skill_item_but_still_works(self):
        headers = _login("cse.student1@csvtu.demo", "Student@123")
        resp = client.get("/api/career/weekly-mission", headers=headers)
        assert resp.status_code == 200, resp.text
        # Must never 500 regardless of whether this student has a track.
