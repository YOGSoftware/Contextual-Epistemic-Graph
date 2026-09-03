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

from governance import GovernanceAction, InMemoryGovernanceRepository, decide

from .builders import V1, Authority, Lineage, activity, agent, protocol_proposal


def test_exact_latest_history_and_equal_replay(lineage: Lineage) -> None:
    proposal = protocol_proposal(lineage, agent(lineage, "coordinator"))
    repository = InMemoryGovernanceRepository()
    repository.append(proposal)
    repository.append(proposal)
    assert repository.get_exact(proposal.id, V1) == proposal
    assert repository.latest(proposal.id) == proposal
    assert repository.history(proposal.id) == (proposal,)


def test_conflicting_replay_stale_and_cross_category_reuse(lineage: Lineage) -> None:
    proposal = protocol_proposal(lineage, agent(lineage, "coordinator"))
    repository = InMemoryGovernanceRepository()
    repository.append(proposal)
    with pytest.raises(AdversarialInputError, match="conflicting content"):
        repository.append(replace(proposal, rationale="changed"))

    newer = replace(proposal, version=Version(2))
    fresh = InMemoryGovernanceRepository()
    fresh.append(newer)
    with pytest.raises(StaleVersionError):
        fresh.append(proposal)

    policy = proposal.policy
    decision = decide(
        proposal,
        (),
        activity(
            lineage,
            GovernanceAction.DECIDE,
            proposal.proposer,
            "repository-decision",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    categories = InMemoryGovernanceRepository()
    categories.append(policy)
    with pytest.raises(AdversarialInputError, match="record categories"):
        categories.append(replace(decision, id=policy.id))


def test_repository_capacity_and_malformed_inputs(lineage: Lineage) -> None:
    proposal = protocol_proposal(lineage, agent(lineage, "coordinator"))
    repository = InMemoryGovernanceRepository(capacity=1)
    repository.append(proposal)
    with pytest.raises(ResourceLimitError):
        repository.append(replace(proposal, id=Id(IdKind.PROPOSAL, "another-proposal")))
    with pytest.raises(MalformedInputError):
        repository.append("bad")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        repository.get_exact("bad", V1)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        InMemoryGovernanceRepository(capacity=True)
