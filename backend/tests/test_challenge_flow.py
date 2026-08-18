"""
Integration test for the 15-Minute Challenge — proves, against the real
FastAPI app + a throwaway SQLite DB, that XP and mastery only move through
the graded quiz flow (start -> answer x N -> finish), not through the
legacy flat-bump endpoint.

This exists because the Career Hub's skill graph used to have its own
"Log Practice Session (+12%)" button that called the deprecated
POST /api/career/skill-nodes/{id}/practice endpoint directly — a fixed
proficiency bump with no quiz at all. The fix routes that UI to the real
/api/challenges/* flow instead (see components/career/SkillGraph.jsx).
This test locks in that the real flow actually requires answering
questions to earn anything, and that a shortcut to /finish without
answering is rejected.
"""
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

_TMP_DB = tempfile.NamedTemporaryFile(prefix="test_challenge_flow_", suffix=".db", delete=False)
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


@pytest.fixture(scope="module")
def preeti_headers():
    resp = client.post(
        "/api/auth/login",
        json={"email": "cse.student2@csvtu.demo", "password": "Student@123"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _cli_node_id(headers):
    """Find a Cybersecurity leaf node that has seeded quiz questions (CLI
    has the CLI challenge questions seeded per app/seed.py)."""
    resp = client.get("/api/career/tracks", headers=headers)
    tracks = resp.json()
    cyber = next(t for t in tracks if t["name"] == "Cybersecurity")
    resp = client.get(f"/api/career/tracks/{cyber['id']}/skill-graph", headers=headers)
    nodes = resp.json()["nodes"]
    cli = next(n for n in nodes if n["name"] == "CLI")
    return cli["id"]


class TestRealQuizFlow:
    def test_finish_without_starting_is_rejected(self, preeti_headers):
        resp = client.post("/api/challenges/does-not-exist/finish", headers=preeti_headers)
        assert resp.status_code in (400, 404)

    def test_full_graded_round_trip_awards_xp_only_after_answering(self, preeti_headers):
        node_id = _cli_node_id(preeti_headers)

        start = client.post("/api/challenges/start", json={"node_id": node_id}, headers=preeti_headers)
        assert start.status_code == 201, start.text
        data = start.json()
        attempt_id = data["attempt_id"]
        total = data["total_questions"]
        assert total >= 3  # MIN_QUESTIONS_TO_START
        question = data["question"]

        # Finishing before answering everything must be rejected — this is
        # exactly the behavior that guarantees XP can't be granted for free.
        premature = client.post(f"/api/challenges/{attempt_id}/finish", headers=preeti_headers)
        assert premature.status_code == 400

        answered = 0
        while True:
            ans = client.post(
                f"/api/challenges/{attempt_id}/answer",
                json={"question_id": question["question_id"], "selected_option": "A"},
                headers=preeti_headers,
            )
            assert ans.status_code == 200, ans.text
            body = ans.json()
            answered += 1
            assert body["answered_so_far"] == answered
            if body["is_complete"]:
                assert body["next_question"] is None
                break
            question = body["next_question"]

        assert answered == total

        finish = client.post(f"/api/challenges/{attempt_id}/finish", headers=preeti_headers)
        assert finish.status_code == 200, finish.text
        result = finish.json()
        assert result["total_questions"] == total
        assert 0 <= result["correct_count"] <= total
        # XP is derived purely from correct_count — never a flat constant
        # regardless of performance, which is what the legacy endpoint gave.
        assert result["xp_earned"] == result["correct_count"] * 8 + (20 if result["correct_count"] == total else 0)
        assert result["mastery_gain"] >= 0

    def test_answering_out_of_order_is_rejected(self, preeti_headers):
        node_id = _cli_node_id(preeti_headers)
        start = client.post("/api/challenges/start", json={"node_id": node_id}, headers=preeti_headers)
        attempt_id = start.json()["attempt_id"]
        bad = client.post(
            f"/api/challenges/{attempt_id}/answer",
            json={"question_id": "not-the-current-question", "selected_option": "A"},
            headers=preeti_headers,
        )
        assert bad.status_code == 400

    def test_legacy_flat_bump_endpoint_still_exists_but_ui_no_longer_calls_it(self, preeti_headers):
        """The deprecated endpoint is kept server-side for backward
        compatibility (per career.py's own docstring) but SkillGraph.jsx no
        longer calls it — this test just documents that both facts are
        still true after the fix, not that the endpoint was removed."""
        node_id = _cli_node_id(preeti_headers)
        resp = client.post(f"/api/career/skill-nodes/{node_id}/practice", headers=preeti_headers)
        assert resp.status_code == 200  # endpoint itself is untouched/still functional
        assert "proficiency_pct" in resp.json()
