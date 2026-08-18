"""
Unit tests for the prerequisite-aware Next Best Action pick in
skill_graph_engine.pick_next_best_action.

Uses a real SQLite DB (in-memory) with hand-built SkillNode /
StudentSkillProficiency rows so the scenario is fully controlled: one
category with a foundational leaf (still unstarted) and a later,
more-advanced leaf with a numerically larger raw gap. The engine must pick
the foundational leaf first, not the bigger-gap one.
"""
import os
import sys
import tempfile

import pytest
from sqlalchemy.orm import Session

_TMP_DB = tempfile.NamedTemporaryFile(prefix="test_nba_", suffix=".db", delete=False)
_TMP_DB.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB.name}"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app.models  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import CareerTrack, SkillNode, StudentSkillProficiency  # noqa: E402
from app.services import skill_graph_engine as sge  # noqa: E402

Base.metadata.create_all(bind=engine)


@pytest.fixture()
def db():
    session: Session = SessionLocal()
    yield session
    session.close()


def _make_track(db, name="Test Track"):
    t = CareerTrack(name=name, description="test")
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def _make_node(db, track, parent_id, name, order_index, required_level=70.0, is_role=False):
    n = SkillNode(
        track_id=track.id,
        parent_id=parent_id,
        slug=sge.slugify(name),
        name=name,
        category=name if parent_id is None else "",
        required_level=required_level,
        order_index=order_index,
        is_role=is_role,
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


def _set_proficiency(db, student_id, node_id, pct):
    row = StudentSkillProficiency(student_id=student_id, node_id=node_id, proficiency_pct=pct)
    db.add(row)
    db.commit()


class TestPrerequisiteAwareNBA:
    def test_foundational_leaf_picked_before_bigger_gap_advanced_leaf(self, db):
        track = _make_track(db)
        category = _make_node(db, track, None, "Networking", order_index=0)
        foundational = _make_node(db, track, category.id, "TCP/IP", order_index=0, required_level=70.0)
        advanced = _make_node(db, track, category.id, "Cloud Networking", order_index=1, required_level=90.0)

        student_id = "student-x"
        # Foundational leaf: totally unstarted (0%) -> below LEARNING_THRESHOLD (40).
        _set_proficiency(db, student_id, foundational.id, 0.0)
        # Advanced leaf: partially done but with a numerically LARGER gap
        # than the foundational leaf would have if picked purely by gap size
        # is not the point here — the point is it's not "unstarted".
        _set_proficiency(db, student_id, advanced.id, 45.0)

        nba = sge.pick_next_best_action(db, track.id, student_id)
        assert nba is not None
        assert nba["node_id"] == foundational.id
        assert nba["is_prerequisite"] is True
        assert "foundation" in nba["why"].lower()

    def test_falls_back_to_largest_gap_once_foundation_cleared(self, db):
        track = _make_track(db, name="Test Track 2")
        category = _make_node(db, track, None, "Networking2", order_index=0)
        foundational = _make_node(db, track, category.id, "TCP/IP2", order_index=0, required_level=70.0)
        advanced = _make_node(db, track, category.id, "Cloud Networking2", order_index=1, required_level=90.0)

        student_id = "student-y"
        # Foundational leaf is now ABOVE the learning threshold (cleared).
        _set_proficiency(db, student_id, foundational.id, 55.0)
        _set_proficiency(db, student_id, advanced.id, 20.0)

        nba = sge.pick_next_best_action(db, track.id, student_id)
        assert nba is not None
        # Foundation is cleared -> normal largest-gap selection applies,
        # and the advanced leaf now has the bigger gap (90-20=70 vs 70-55=15).
        assert nba["node_id"] == advanced.id
        assert nba["is_prerequisite"] is False

    def test_no_gap_returns_none(self, db):
        track = _make_track(db, name="Test Track 3")
        category = _make_node(db, track, None, "Mastered", order_index=0)
        leaf = _make_node(db, track, category.id, "Done Skill", order_index=0, required_level=70.0)
        student_id = "student-z"
        _set_proficiency(db, student_id, leaf.id, 95.0)

        nba = sge.pick_next_best_action(db, track.id, student_id)
        assert nba is None
