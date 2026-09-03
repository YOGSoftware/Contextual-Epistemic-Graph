from __future__ import annotations

from dataclasses import replace

import pytest
from core import MalformedInputError, Version
from reputation import EstimateStatus
from validation import OutcomeStatus, ReviewVerdict

from economics import (
    EconomicsAction,
    RewardReason,
    derive_reward_reasons,
    record_contribution,
)

from .builders import (
    Authority,
    Lineage,
    agent,
    economics_activity,
    outcome_with_reviews,
)


def test_reason_classifier_is_explicit_and_ordered() -> None:
    assert derive_reward_reasons(OutcomeStatus.PROCEDURALLY_SUPPORTED, None) == (
        RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH,
        RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE,
    )
    assert derive_reward_reasons(OutcomeStatus.CONTESTED, EstimateStatus.ABSTAIN) == (
        RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH,
        RewardReason.UNRESOLVED_VALIDATION,
        RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE,
        RewardReason.REPUTATION_ABSTAINS,
    )


def test_domain_records_reject_derived_field_tampering(lineage: Lineage) -> None:
    outcome, _, author = outcome_with_reviews(
        lineage, (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS)
    )
    coordinator = agent(lineage, "economics-coordinator")
    contribution = record_contribution(
        outcome,
        author,
        economics_activity(
            lineage,
            EconomicsAction.RECORD_CONTRIBUTION,
            coordinator,
            "domain",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    with pytest.raises(MalformedInputError, match="exact submission author"):
        replace(contribution, contributor=coordinator)
    with pytest.raises(MalformedInputError, match="version"):
        replace(contribution, version="1")  # type: ignore[arg-type]


def test_reason_classifier_rejects_malformed_status() -> None:
    with pytest.raises(MalformedInputError):
        derive_reward_reasons("supported", None)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        derive_reward_reasons(
            OutcomeStatus.PROCEDURALLY_SUPPORTED,
            Version(1),  # type: ignore[arg-type]
        )
