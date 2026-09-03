from __future__ import annotations

from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)
from validation import ReviewVerdict

from economics import (
    ContributionEvent,
    EconomicsAction,
    InMemoryEconomicsRepository,
    define_no_transfer_mechanism,
    propose_reward,
    record_contribution,
)

from .builders import (
    Authority,
    Lineage,
    agent,
    economics_activity,
    outcome_with_reviews,
)

V1 = Version(1)


def _record(lineage: Lineage) -> ContributionEvent:
    outcome, _, author = outcome_with_reviews(
        lineage, (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS)
    )
    coordinator = agent(lineage, "economics-coordinator")
    return record_contribution(
        outcome,
        author,
        economics_activity(
            lineage,
            EconomicsAction.RECORD_CONTRIBUTION,
            coordinator,
            "repository",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def test_repository_exact_latest_history_and_idempotent_replay(
    lineage: Lineage,
) -> None:
    record = _record(lineage)
    repository = InMemoryEconomicsRepository()
    repository.append(record)
    repository.append(record)

    assert repository.get_exact(record.id, V1) == record
    assert repository.latest(record.id) == record
    assert repository.history(record.id) == (record,)


def test_repository_rejects_conflicting_replay_and_stale_revision(
    lineage: Lineage,
) -> None:
    record = _record(lineage)
    repository = InMemoryEconomicsRepository()
    repository.append(record)
    with pytest.raises(AdversarialInputError, match="conflicting content"):
        repository.append(replace(record, method="changed"))

    second_repository = InMemoryEconomicsRepository()
    second_repository.append(replace(record, version=Version(2)))
    with pytest.raises(StaleVersionError):
        second_repository.append(record)


def test_repository_rejects_cross_category_identity_reuse(lineage: Lineage) -> None:
    record = _record(lineage)
    coordinator = agent(lineage, "economics-coordinator")
    mechanism = define_no_transfer_mechanism(
        1,
        1,
        economics_activity(
            lineage,
            EconomicsAction.DEFINE_MECHANISM,
            coordinator,
            "repository-mechanism",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    repository = InMemoryEconomicsRepository()
    proposal = propose_reward(
        record,
        mechanism,
        economics_activity(
            lineage,
            EconomicsAction.PROPOSE_REWARD,
            coordinator,
            "repository-proposal",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    repository.append(proposal)
    with pytest.raises(AdversarialInputError, match="record categories"):
        repository.append(replace(mechanism, id=proposal.id))


def test_repository_capacity_and_malformed_inputs(lineage: Lineage) -> None:
    record = _record(lineage)
    repository = InMemoryEconomicsRepository(capacity=1)
    repository.append(record)
    with pytest.raises(ResourceLimitError):
        repository.append(replace(record, id=Id(IdKind.RESULT, "another")))
    with pytest.raises(MalformedInputError):
        repository.get_exact("bad", V1)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        repository.append("bad")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        InMemoryEconomicsRepository(capacity=True)
