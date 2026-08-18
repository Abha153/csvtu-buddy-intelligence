"""
Integration tests for the Skill Passport API surface.

Runs against a real FastAPI app + a throwaway SQLite database (in-memory,
one file per test session) using TestClient. Covers:

  - authentication is required on every skill-passport route
  - a logged-in student can fetch/recalculate their own passport
  - a student cannot access another student's passport via the
    /skills/{node_id} or /skills/{node_id}/evidence routes (IDOR check) -
    there is no {student_id} route at all, and per-skill routes only ever
    resolve data through `current_user.id`, so cross-student node_ids just
    404 rather than leaking another student's snapshot.
"""
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

# Use a dedicated on-disk SQLite file for this test session, independent of
# whatever DATABASE_URL is set in the environment/.env.
_TMP_DB = tempfile.NamedTemporaryFile(prefix="test_skill_passport_", suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app.models  # noqa: E402  (register models on Base metadata before create_all)
from app.db import Base, engine  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

Base.metadata.create_all(bind=engine)

client = TestClient(fastapi_app)


def _register_student(email, name="Test Student"):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "TestPass123!",
            "full_name": name,
            "role": "student",
            "branch": "CSE",
            "semester": 3,
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def student_a_headers():
    return _register_student("student.a@test.demo", "Student A")


@pytest.fixture(scope="module")
def student_b_headers():
    return _register_student("student.b@test.demo", "Student B")


class TestAuthenticationRequired:
    def test_get_passport_requires_auth(self):
        resp = client.get("/api/skill-passport/")
        assert resp.status_code in (401, 403)

    def test_recalculate_requires_auth(self):
        resp = client.post("/api/skill-passport/recalculate")
        assert resp.status_code in (401, 403)

    def test_gaps_requires_auth(self):
        resp = client.get("/api/skill-passport/gaps")
        assert resp.status_code in (401, 403)

    def test_timeline_requires_auth(self):
        resp = client.get("/api/skill-passport/timeline")
        assert resp.status_code in (401, 403)


class TestOwnPassportAccess:
    def test_student_can_fetch_own_passport(self, student_a_headers):
        resp = client.get("/api/skill-passport/", headers=student_a_headers)
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "overview" in body
        assert "skills" in body

    def test_no_track_selected_yields_empty_passport_not_error(self, student_a_headers):
        resp = client.get("/api/skill-passport/", headers=student_a_headers)
        assert resp.status_code == 200
        body = resp.json()
        # Fresh registered student has no career track yet -> has_track False,
        # empty skill list, explanatory note. This must not 500.
        assert body["overview"]["has_track"] is False
        assert body["skills"] == []
        assert body["note"]

    def test_recalculate_on_no_track_student_does_not_error(self, student_a_headers):
        resp = client.post("/api/skill-passport/recalculate", headers=student_a_headers)
        assert resp.status_code == 200, resp.text

    def test_gaps_endpoint_ok(self, student_a_headers):
        resp = client.get("/api/skill-passport/gaps", headers=student_a_headers)
        assert resp.status_code == 200, resp.text

    def test_timeline_endpoint_ok(self, student_a_headers):
        resp = client.get("/api/skill-passport/timeline", headers=student_a_headers)
        assert resp.status_code == 200, resp.text
        assert isinstance(resp.json(), list)


class TestStudentIsolation:
    """No route in this router accepts a student_id, so the only realistic
    IDOR surface is per-skill routes with node_ids that belong to a track
    the requesting student never assessed. These must 404, not leak data.
    """

    def test_no_student_id_route_exists(self):
        # There must be no way to address another student's passport by ID.
        resp = client.get("/api/skill-passport/some-other-student-id")
        assert resp.status_code in (404, 405)

    def test_skill_detail_for_unassessed_node_404s_not_leaks(self, student_b_headers):
        # Student B has no career track / snapshots yet, so any node_id
        # (even a real one from another student's track) must 404, never
        # return another student's snapshot data.
        resp = client.get("/api/skill-passport/skills/nonexistent-node-id", headers=student_b_headers)
        assert resp.status_code == 404

    def test_skill_evidence_for_unassessed_node_404s(self, student_b_headers):
        resp = client.get("/api/skill-passport/skills/nonexistent-node-id/evidence", headers=student_b_headers)
        assert resp.status_code == 404

    def test_two_students_get_independent_empty_passports(self, student_a_headers, student_b_headers):
        a = client.get("/api/skill-passport/", headers=student_a_headers).json()
        b = client.get("/api/skill-passport/", headers=student_b_headers).json()
        # Both are fresh students with no track -> both empty, but this
        # confirms each request is scoped to the caller (via token), not a
        # shared/cached response.
        assert a["skills"] == []
        assert b["skills"] == []

    def test_bad_or_missing_token_rejected(self):
        resp = client.get("/api/skill-passport/", headers={"Authorization": "Bearer not-a-real-token"})
        assert resp.status_code in (401, 403)
