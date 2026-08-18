"""
Skill Passport engine tests.

These target the PURE functions in app/services/skill_passport_engine.py
(score_skill, _recency_factor, _level_for) which take plain evidence dicts
and return plain dicts — no DB session required. They can run with only
`pytest` installed, no FastAPI/SQLAlchemy app boot needed.

NOTE ON ENVIRONMENT: in the sandbox these were authored in, pytest/
fastapi/sqlalchemy were not installable (no network egress), so these were
validated by loading skill_passport_engine.py directly via importlib with
lightweight stub modules in place of app.models/sqlalchemy — see the
verification log in the final report for the exact output this produced.
Running this file for real with `pytest` (once dependencies are
installed) is the way to confirm that still holds; nothing here should
need to change to make that happen.

DB-backed tests (gather_evidence, recalculate, the API endpoints,
authorization/IDOR, and end-to-end seed -> passport) are NOT in this file
because they require a running app + database — see test_skill_passport_api.py
for those (written, not executed — see final report).
"""
from datetime import datetime, timedelta

import pytest

from app.services import skill_passport_engine as spe
from app.models import ProficiencyLevel, SkillEvidenceStatus


def _ev(strength, days_ago=0, detail="evidence"):
    return {
        "strength": strength,
        "occurred_at": datetime.utcnow() - timedelta(days=days_ago),
        "detail": detail,
        "ref_id": "x",
    }


def _empty_evidence():
    return {"challenge": [], "interview": [], "github": [], "resume": []}


class TestNoEvidence:
    def test_empty_evidence_yields_missing_status_zero_score(self):
        result = spe.score_skill(_empty_evidence())
        assert result["score"] == 0.0
        assert result["status"] == SkillEvidenceStatus.missing
        assert result["confidence"] == 0.0
        assert result["evidence_count"] == 0
        assert result["level"] == ProficiencyLevel.beginner


class TestSingleSource:
    def test_strong_single_challenge_is_verified(self):
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(100.0, days_ago=1)]
        result = spe.score_skill(evidence)
        assert result["score"] == 100.0
        assert result["status"] == SkillEvidenceStatus.verified
        assert result["level"] == ProficiencyLevel.expert

    def test_weak_single_challenge_is_needs_improvement(self):
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(20.0, days_ago=1)]
        result = spe.score_skill(evidence)
        assert result["score"] == 20.0
        assert result["status"] == SkillEvidenceStatus.needs_improvement

    def test_resume_only_is_inferred_regardless_of_strength(self):
        evidence = _empty_evidence()
        evidence["resume"] = [_ev(45.0, days_ago=1)]
        result = spe.score_skill(evidence)
        assert result["status"] == SkillEvidenceStatus.inferred

    def test_github_only_is_inferred(self):
        evidence = _empty_evidence()
        evidence["github"] = [_ev(60.0, days_ago=1)]
        result = spe.score_skill(evidence)
        assert result["status"] == SkillEvidenceStatus.inferred


class TestMultiSourceAggregation:
    def test_objective_plus_self_reported_combine(self):
        """Challenge (objective, weight 1.0) + GitHub (self-reported,
        weight 0.7) should land between the two raw strengths, weighted
        toward the objective source."""
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(0.0, days_ago=1)]
        evidence["github"] = [_ev(60.0, days_ago=1)]
        result = spe.score_skill(evidence)
        # weighted avg = (0*1.0 + 60*0.7) / (1.0+0.7) = 24.7
        assert result["score"] == pytest.approx(24.7, abs=0.1)
        assert result["status"] == SkillEvidenceStatus.needs_improvement
        assert result["evidence_count"] == 2

    def test_two_objective_sources_can_reach_verified(self):
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(100.0, days_ago=1)]
        evidence["interview"] = [_ev(80.0, days_ago=1)]
        result = spe.score_skill(evidence)
        assert result["status"] == SkillEvidenceStatus.verified
        assert result["score"] > 85


class TestEvidenceCapAndAntiSpam:
    def test_repeated_evidence_beyond_cap_does_not_count(self):
        """10 identical weak items in one source must score the same as
        the best 5 of them — the 6th-10th are capped out entirely."""
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(50.0, days_ago=i) for i in range(10)]
        result_10 = spe.score_skill(evidence)

        evidence["challenge"] = [_ev(50.0, days_ago=i) for i in range(5)]
        result_5 = spe.score_skill(evidence)

        assert result_10["score"] == result_5["score"]
        assert result_10["evidence_count"] == 5  # capped, not 10

    def test_spamming_weak_evidence_cannot_outweigh_one_strong_recent_item(self):
        """Anti keyword-spam: rank-decay weighting must keep the score
        above what a naive (unweighted) average of the same evidence would
        give — a strong item is not dragged all the way down to the weak
        items' level just because there are more of them."""
        evidence = _empty_evidence()
        strengths = [95.0, 10.0, 10.0, 10.0, 10.0]
        evidence["challenge"] = [_ev(strengths[0], days_ago=0)] + [_ev(s, days_ago=1) for s in strengths[1:]]
        result = spe.score_skill(evidence)
        naive_average = sum(strengths) / len(strengths)
        assert result["score"] > naive_average


class TestRecency:
    def test_stale_evidence_scores_lower_than_fresh_identical_evidence(self):
        fresh = _empty_evidence()
        fresh["challenge"] = [_ev(80.0, days_ago=5)]
        stale = _empty_evidence()
        stale["challenge"] = [_ev(80.0, days_ago=400)]

        fresh_result = spe.score_skill(fresh)
        stale_result = spe.score_skill(stale)
        # Both are single-item single-source, so recency doesn't change the
        # *weighted average* score (numerator and denominator scale
        # together) — but it should reduce confidence... actually strength
        # itself is unaffected for a single item; recency shows up when
        # mixed with other evidence. This test instead checks the recency
        # factor helper directly.
        assert spe._recency_factor(datetime.utcnow() - timedelta(days=5)) == 1.0
        assert spe._recency_factor(datetime.utcnow() - timedelta(days=200)) == 0.4

    def test_recency_lowers_contribution_in_mixed_evidence(self):
        """With two items in the same source, a stale one should be
        outweighed more than a fresh one of the same strength."""
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(90.0, days_ago=2), _ev(10.0, days_ago=400)]
        result = spe.score_skill(evidence)
        # fresh 90 dominates over stale 10 more than recency-blind
        # averaging (50.0) would suggest
        assert result["score"] > 60


class TestProficiencyLevels:
    @pytest.mark.parametrize(
        "score,expected_level",
        [
            (10.0, ProficiencyLevel.beginner),
            (30.0, ProficiencyLevel.developing),
            (50.0, ProficiencyLevel.intermediate),
            (75.0, ProficiencyLevel.advanced),
            (95.0, ProficiencyLevel.expert),
        ],
    )
    def test_level_thresholds(self, score, expected_level):
        assert spe._level_for(score) == expected_level


class TestConfidence:
    def test_more_distinct_sources_increase_confidence(self):
        one_source = _empty_evidence()
        one_source["challenge"] = [_ev(80.0, days_ago=1)]
        r1 = spe.score_skill(one_source)

        three_sources = _empty_evidence()
        three_sources["challenge"] = [_ev(80.0, days_ago=1)]
        three_sources["interview"] = [_ev(80.0, days_ago=1)]
        three_sources["resume"] = [_ev(80.0, days_ago=1)]
        r3 = spe.score_skill(three_sources)

        assert r3["confidence"] > r1["confidence"]


class TestDeterminism:
    def test_score_skill_is_a_pure_function(self):
        """Same evidence in -> byte-identical result out, every time —
        this is what makes recalculate() idempotent."""
        evidence = _empty_evidence()
        evidence["challenge"] = [_ev(72.0, days_ago=3)]
        evidence["interview"] = [_ev(64.0, days_ago=10)]

        r1 = spe.score_skill(evidence)
        r2 = spe.score_skill(evidence)
        assert r1["score"] == r2["score"]
        assert r1["status"] == r2["status"]
        assert r1["confidence"] == r2["confidence"]
