"""Unit tests for the moderation decision logic."""

from unittest.mock import MagicMock, patch

import pytest

from app.schemas import ModerationVerdict
from app.services.moderation_service import _make_decision


class TestMakeDecision:
    """Test the threshold-based decision logic."""

    def test_auto_approve_clean_review(self):
        verdict = ModerationVerdict(
            spam_score=0.1,
            toxicity_score=0.1,
            policy_violation=False,
            reasoning="Clean review",
        )
        assert _make_decision(verdict) == "auto_approved"

    def test_hold_moderate_spam(self):
        verdict = ModerationVerdict(
            spam_score=0.5,
            toxicity_score=0.1,
            policy_violation=False,
            reasoning="Moderate spam indicators",
        )
        assert _make_decision(verdict) == "held_for_review"

    def test_hold_moderate_toxicity(self):
        verdict = ModerationVerdict(
            spam_score=0.1,
            toxicity_score=0.5,
            policy_violation=False,
            reasoning="Moderate toxicity",
        )
        assert _make_decision(verdict) == "held_for_review"

    def test_hold_policy_violation(self):
        verdict = ModerationVerdict(
            spam_score=0.1,
            toxicity_score=0.1,
            policy_violation=True,
            reasoning="Policy violation detected",
        )
        assert _make_decision(verdict) == "held_for_review"

    def test_reject_high_spam(self):
        verdict = ModerationVerdict(
            spam_score=0.9,
            toxicity_score=0.1,
            policy_violation=False,
            reasoning="High spam score",
        )
        assert _make_decision(verdict) == "rejected"

    def test_reject_high_toxicity(self):
        verdict = ModerationVerdict(
            spam_score=0.1,
            toxicity_score=0.9,
            policy_violation=False,
            reasoning="High toxicity",
        )
        assert _make_decision(verdict) == "rejected"

    def test_boundary_approve_threshold(self):
        verdict = ModerationVerdict(
            spam_score=0.29,
            toxicity_score=0.29,
            policy_violation=False,
            reasoning="Just under threshold",
        )
        assert _make_decision(verdict) == "auto_approved"

    def test_boundary_reject_threshold(self):
        verdict = ModerationVerdict(
            spam_score=0.81,
            toxicity_score=0.1,
            policy_violation=False,
            reasoning="Just over reject threshold",
        )
        assert _make_decision(verdict) == "rejected"
