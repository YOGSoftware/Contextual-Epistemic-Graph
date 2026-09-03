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

from ai import InMemoryAIRepository, SafetySeverity, build_proposal

from .builders import (
    NOW,
    V1,
    Authority,
    Fixture,
    citation,
    finding,
)


def _proposal(fixture: Fixture):
    return build_proposal(
        fixture.candidate,
        fixture.task,
        fixture.ranking,
        fixture.run,
        fixture.output,
        (citation(fixture),),
        (),
        provenance=fixture.lineage.next_ref("repository-proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=Authority(),
        provenance_resolver=fixture.lineage.store,
    )


def test_exact_latest_history_and_idempotent_replay(fixture: Fixture) -> None:
    record = _proposal(fixture)
    repository = InMemoryAIRepository()
    repository.append(record)
    repository.append(record)

    assert repository.get_exact(record.id, record.version) == record
    assert repository.latest(record.id) == record
    assert repository.history(record.id) == (record,)


def test_conflicting_replay_and_cross_category_reuse_are_adversarial(
    fixture: Fixture,
) -> None:
    record = _proposal(fixture)
    repository = InMemoryAIRepository()
    repository.append(record)
    with pytest.raises(AdversarialInputError, match="conflicting content"):
        repository.append(replace(record, method="changed-method"))
    trace = citation(fixture, "repository-citation")
    other_repository = InMemoryAIRepository()
    other_repository.append(trace)
    with pytest.raises(AdversarialInputError, match="record categories"):
        other_repository.append(
            replace(
                finding(
                    fixture,
                    SafetySeverity.REVIEW,
                    "repository-finding",
                ),
                id=trace.id,
            )
        )


def test_stale_revision_and_capacity_are_typed(fixture: Fixture) -> None:
    repository = InMemoryAIRepository(capacity=1)
    repository.append(replace(fixture.run, version=Version(2)))
    with pytest.raises(StaleVersionError):
        repository.append(fixture.run)
    second = replace(
        fixture.run,
        id=Id(IdKind.ACTIVITY, "second-ai-run"),
    )
    with pytest.raises(ResourceLimitError):
        repository.append(second)


def test_malformed_repository_inputs_are_rejected(fixture: Fixture) -> None:
    repository = InMemoryAIRepository()
    with pytest.raises(MalformedInputError):
        repository.append("not-an-ai-record")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        repository.get_exact("bad", V1)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        InMemoryAIRepository(capacity=True)
