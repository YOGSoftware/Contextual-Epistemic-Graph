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

from reputation import (
    DecayPolicy,
    DomainProfile,
    InMemoryReputationRepository,
    ReputationAction,
    record_event,
)

from .builders import (
    DOMAIN,
    Authority,
    Lineage,
    agent,
    outcome_with_reviews,
    reputation_activity,
)

V1 = Version(1)


def _record(lineage: Lineage):
    outcome, reviews = outcome_with_reviews(lineage, (ReviewVerdict.SUPPORTS,) * 2)
    coordinator = agent(lineage, "repository-coordinator")
    return record_event(
        outcome,
        reviews[0],
        DOMAIN,
        V1,
        reputation_activity(
            lineage, ReputationAction.RECORD_EVENT, coordinator, "repository-event"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def test_repository_exact_latest_history_and_idempotent_replay(
    lineage: Lineage,
) -> None:
    record = _record(lineage)
    repository = InMemoryReputationRepository()
    repository.append(record)
    repository.append(record)

    assert repository.get_exact(record.id, V1) == record
    assert repository.latest(record.id) == record
    assert repository.history(record.id) == (record,)


def test_repository_rejects_conflicting_replay(lineage: Lineage) -> None:
    record = _record(lineage)
    repository = InMemoryReputationRepository()
    repository.append(record)
    with pytest.raises(AdversarialInputError, match="conflicting content"):
        repository.append(replace(record, method="changed-method"))


def test_repository_rejects_cross_category_identity_reuse(lineage: Lineage) -> None:
    record = _record(lineage)
    repository = InMemoryReputationRepository()
    repository.append(record)
    profile = DomainProfile(
        id=record.id,
        version=record.version,
        provenance=record.provenance,
        timestamp=record.timestamp,
        uncertainty=record.uncertainty,
        subject=record.subject,
        domain=record.domain,
        domain_version=record.domain_version,
        events=(record,),
        aligned_count=1,
        abstention_count=0,
        unresolved_count=0,
        observation_start=record.timestamp,
        observation_end=record.timestamp,
        decay=DecayPolicy.NONE,
        activity=record.activity,
        method=record.method,
    )
    with pytest.raises(AdversarialInputError, match="record categories"):
        repository.append(profile)


def test_repository_rejects_stale_revision(lineage: Lineage) -> None:
    record = _record(lineage)
    repository = InMemoryReputationRepository()
    repository.append(replace(record, version=Version(2)))
    with pytest.raises(StaleVersionError):
        repository.append(record)


def test_repository_capacity_and_malformed_lookups(lineage: Lineage) -> None:
    record = _record(lineage)
    repository = InMemoryReputationRepository(capacity=1)
    repository.append(record)
    second = replace(record, id=Id(IdKind.RESULT, "second-reputation-event"))
    with pytest.raises(ResourceLimitError):
        repository.append(second)
    with pytest.raises(MalformedInputError):
        repository.get_exact("not-an-id", V1)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        InMemoryReputationRepository(capacity=True)
