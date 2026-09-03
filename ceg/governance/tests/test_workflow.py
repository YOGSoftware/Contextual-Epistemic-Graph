from __future__ import annotations

from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    CoreError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)

from governance import (
    AppealDestination,
    AuthorizationError,
    DecisionReason,
    DecisionStatus,
    GovernanceAction,
    GovernanceConflict,
    GovernanceSignal,
    RouteStatus,
    VoteChoice,
    decide,
    publish_policy,
    record_vote,
    route_appeal,
)

from .builders import (
    Authority,
    Lineage,
    activity,
    agent,
    protocol_proposal,
)


def test_protocol_votes_are_preserved_but_do_not_auto_ratify(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    proposal = protocol_proposal(lineage, coordinator)
    voters = (agent(lineage, "z-voter"), agent(lineage, "a-voter"))
    votes = tuple(
        record_vote(
            proposal,
            VoteChoice.SUPPORT,
            "Support records a preference, not factual truth",
            (),
            activity(
                lineage,
                GovernanceAction.RECORD_VOTE,
                voter,
                voter.id.value,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        for voter in voters
    )
    decision = decide(
        proposal,
        votes,
        activity(
            lineage,
            GovernanceAction.DECIDE,
            coordinator,
            "decision",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert decision.status is DecisionStatus.DEFERRED
    assert decision.decider is coordinator
    assert decision.support_count == 2
    assert decision.oppose_count == decision.abstain_count == 0
    assert tuple(vote.voter.id.value for vote in decision.votes) == (
        "a-voter",
        "z-voter",
    )
    assert decision.reasons[0] is DecisionReason.MANUAL_RATIFICATION_REQUIRED
    with pytest.raises(MalformedInputError, match="counts must be derived"):
        replace(decision, support_count=3)


def test_conflicted_votes_remain_visible_but_are_excluded(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    proposal = protocol_proposal(lineage, coordinator)
    voter = agent(lineage, "conflicted")
    vote = record_vote(
        proposal,
        VoteChoice.SUPPORT,
        "Disclose the relevant financial and role conflicts",
        (GovernanceConflict.ROLE, GovernanceConflict.FINANCIAL),
        activity(
            lineage,
            GovernanceAction.RECORD_VOTE,
            voter,
            "conflicted",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert vote.conflicts == (
        GovernanceConflict.FINANCIAL,
        GovernanceConflict.ROLE,
    )
    assert not vote.eligible
    decision = decide(
        proposal,
        (vote,),
        activity(
            lineage,
            GovernanceAction.DECIDE,
            coordinator,
            "excluded-decision",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert decision.support_count == 0
    assert decision.excluded_count == 1
    assert GovernanceSignal.DISCLOSED_CONFLICT in decision.signals
    assert GovernanceSignal.NO_ELIGIBLE_VOTES in decision.signals


def test_duplicate_voter_revision_is_adversarial(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    proposal = protocol_proposal(lineage, coordinator)
    voter = agent(lineage, "voter")
    vote = record_vote(
        proposal,
        VoteChoice.SUPPORT,
        "One exact ballot",
        (),
        activity(
            lineage,
            GovernanceAction.RECORD_VOTE,
            voter,
            "vote",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    with pytest.raises(AdversarialInputError, match="only once"):
        decide(
            proposal,
            (vote, replace(vote, id=Id(IdKind.REVIEW, "replay"))),
            activity(
                lineage,
                GovernanceAction.DECIDE,
                coordinator,
                "replay-decision",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
    fabricated = replace(voter, label="fabricated-revision-content")
    with pytest.raises(AdversarialInputError, match="does not match lineage"):
        decide(
            proposal,
            (replace(vote, voter=fabricated),),
            activity(
                lineage,
                GovernanceAction.DECIDE,
                coordinator,
                "fabricated-voter",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_empty_ballot_set_explicitly_signals_no_eligible_votes(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    proposal = protocol_proposal(lineage, coordinator)
    decision = decide(
        proposal,
        (),
        activity(
            lineage,
            GovernanceAction.DECIDE,
            coordinator,
            "empty",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert decision.signals == (GovernanceSignal.NO_ELIGIBLE_VOTES,)
    assert DecisionReason.NO_ELIGIBLE_VOTES in decision.reasons


def test_governance_appeal_remains_pending_and_preserves_decision(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    proposal = protocol_proposal(lineage, coordinator)
    decision = decide(
        proposal,
        (),
        activity(
            lineage,
            GovernanceAction.DECIDE,
            coordinator,
            "decision",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    appellant = agent(lineage, "appellant")
    route = route_appeal(
        decision,
        activity(
            lineage,
            GovernanceAction.ROUTE_APPEAL,
            appellant,
            "route",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert route.decision is decision
    assert route.destination is AppealDestination.GOVERNANCE_REVIEW
    assert route.status is RouteStatus.PENDING


def test_authorization_and_provenance_fail_closed(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    denied = activity(
        lineage,
        GovernanceAction.PUBLISH_POLICY,
        coordinator,
        "denied",
    )
    with pytest.raises(AuthorizationError):
        publish_policy(
            1,
            0,
            denied,
            authority=Authority(allow=False),
            provenance=lineage.store,
        )
    with pytest.raises(MalformedInputError, match="must be bool"):
        publish_policy(
            1,
            0,
            denied,
            authority=Authority(malformed=True),
            provenance=lineage.store,
        )
    with pytest.raises(MissingProvenanceError):
        publish_policy(
            1,
            0,
            denied,
            authority=Authority(),
            provenance=Lineage.create().store,
        )


def test_wrong_action_future_version_and_bounds_are_typed(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    with pytest.raises(MalformedInputError, match="matching"):
        publish_policy(
            1,
            0,
            activity(
                lineage,
                GovernanceAction.DECIDE,
                coordinator,
                "wrong",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(UnsupportedSemanticsError, match="version"):
        publish_policy(
            1,
            0,
            activity(
                lineage,
                GovernanceAction.PUBLISH_POLICY,
                coordinator,
                "future",
                version=Version(2),
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(ResourceLimitError, match="timelock"):
        publish_policy(
            1,
            31_536_001,
            activity(
                lineage,
                GovernanceAction.PUBLISH_POLICY,
                coordinator,
                "timelock",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_vote_limit_is_checked_before_vote_content(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    current = publish_policy(
        1,
        0,
        activity(
            lineage,
            GovernanceAction.PUBLISH_POLICY,
            coordinator,
            "one-vote-policy",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    proposal = protocol_proposal(lineage, coordinator, current)
    with pytest.raises(ResourceLimitError, match="policy limit"):
        decide(
            proposal,
            ("bad", "bad"),  # type: ignore[arg-type]
            activity(
                lineage,
                GovernanceAction.DECIDE,
                coordinator,
                "oversized-ballot",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_authorization_error_uses_shared_core_taxonomy() -> None:
    assert issubclass(AuthorizationError, CoreError)
