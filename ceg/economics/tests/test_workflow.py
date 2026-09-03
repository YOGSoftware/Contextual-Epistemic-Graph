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
from provenance import AgentRef
from validation import Outcome, OutcomeStatus, ReviewVerdict

from economics import (
    AuthorizationError,
    ContributionEvent,
    ContributionKind,
    EconomicsAction,
    MechanismKind,
    MechanismSpec,
    RewardReason,
    RewardStatus,
    define_no_transfer_mechanism,
    propose_reward,
    record_contribution,
    simulate,
)

from .builders import (
    Authority,
    Lineage,
    abstaining_reliability,
    agent,
    economics_activity,
    outcome_with_reviews,
)

V1 = Version(1)


def _contribution(
    lineage: Lineage, verdicts: tuple[ReviewVerdict, ...]
) -> tuple[ContributionEvent, Outcome, AgentRef, AgentRef]:
    outcome, _, author = outcome_with_reviews(lineage, verdicts)
    coordinator = agent(lineage, "economics-coordinator")
    contribution = record_contribution(
        outcome,
        author,
        economics_activity(
            lineage,
            EconomicsAction.RECORD_CONTRIBUTION,
            coordinator,
            "contribution",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    return contribution, outcome, author, coordinator


def _mechanism(lineage: Lineage, coordinator: AgentRef) -> MechanismSpec:
    return define_no_transfer_mechanism(
        26001,
        16,
        economics_activity(
            lineage,
            EconomicsAction.DEFINE_MECHANISM,
            coordinator,
            "mechanism",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def test_records_exact_outcome_context_dissent_and_provenance(
    lineage: Lineage,
) -> None:
    contribution, outcome, author, _ = _contribution(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.REJECTS),
    )

    assert contribution.kind is ContributionKind.VALIDATED_SUBMISSION
    assert contribution.outcome is outcome
    assert contribution.contributor is author
    assert contribution.outcome.submission.candidate.context is (
        outcome.submission.candidate.context
    )
    assert contribution.outcome.status is OutcomeStatus.CONTESTED
    assert contribution.outcome.dissent == outcome.dissent
    assert contribution.outcome.provenance == outcome.provenance
    assert contribution.uncertainty is not None
    assert outcome.reviews[0].rationale not in repr(contribution)


@pytest.mark.parametrize(
    ("verdicts", "expected_status", "has_unresolved_reason"),
    [
        (
            (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
            OutcomeStatus.PROCEDURALLY_SUPPORTED,
            False,
        ),
        (
            (ReviewVerdict.REJECTS, ReviewVerdict.REJECTS),
            OutcomeStatus.PROCEDURALLY_REJECTED,
            False,
        ),
        (
            (ReviewVerdict.SUPPORTS, ReviewVerdict.REJECTS),
            OutcomeStatus.CONTESTED,
            True,
        ),
        (
            (ReviewVerdict.ABSTAIN, ReviewVerdict.ABSTAIN),
            OutcomeStatus.ABSTAIN,
            True,
        ),
    ],
)
def test_reward_control_abstains_for_every_procedural_outcome(
    lineage: Lineage,
    verdicts: tuple[ReviewVerdict, ...],
    expected_status: OutcomeStatus,
    has_unresolved_reason: bool,
) -> None:
    contribution, outcome, _, coordinator = _contribution(lineage, verdicts)
    mechanism = _mechanism(lineage, coordinator)
    proposal = propose_reward(
        contribution,
        mechanism,
        economics_activity(
            lineage, EconomicsAction.PROPOSE_REWARD, coordinator, "proposal"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )

    assert outcome.status is expected_status
    assert proposal.status is RewardStatus.ABSTAIN
    assert proposal.amount_units is None
    assert proposal.asset is None
    assert proposal.contribution is contribution
    assert proposal.mechanism is mechanism
    assert RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH in proposal.reasons
    assert RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE in proposal.reasons
    assert (
        RewardReason.UNRESOLVED_VALIDATION in proposal.reasons
    ) is has_unresolved_reason


def test_confidence_does_not_become_truth_value_or_payment(lineage: Lineage) -> None:
    outcome, _, author = outcome_with_reviews(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
        confidences=(1.0, 1.0),
    )
    coordinator = agent(lineage, "economics-coordinator")
    contribution = record_contribution(
        outcome,
        author,
        economics_activity(
            lineage,
            EconomicsAction.RECORD_CONTRIBUTION,
            coordinator,
            "high-confidence",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    proposal = propose_reward(
        contribution,
        _mechanism(lineage, coordinator),
        economics_activity(
            lineage, EconomicsAction.PROPOSE_REWARD, coordinator, "confidence"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )

    assert proposal.status is RewardStatus.ABSTAIN
    assert proposal.amount_units is None
    assert not hasattr(proposal, "epistemic_state")
    assert not hasattr(proposal, "truth")


def test_reputation_abstention_is_preserved_not_monetized(lineage: Lineage) -> None:
    contribution, _, author, coordinator = _contribution(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
    )
    estimate = abstaining_reliability(lineage, author)
    proposal = propose_reward(
        contribution,
        _mechanism(lineage, coordinator),
        economics_activity(
            lineage, EconomicsAction.PROPOSE_REWARD, coordinator, "reputation"
        ),
        reputation=estimate,
        authority=Authority(),
        provenance=lineage.store,
    )

    assert proposal.reputation is estimate
    assert RewardReason.REPUTATION_ABSTAINS in proposal.reasons
    assert proposal.amount_units is None


def test_simulation_is_deterministic_zero_transfer_control(lineage: Lineage) -> None:
    contribution, _, _, coordinator = _contribution(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
    )
    mechanism = _mechanism(lineage, coordinator)
    activity = economics_activity(
        lineage, EconomicsAction.SIMULATE, coordinator, "simulation"
    )
    first = simulate(
        (contribution,),
        mechanism,
        activity,
        authority=Authority(),
        provenance=lineage.store,
    )
    second = simulate(
        (contribution,),
        mechanism,
        activity,
        authority=Authority(),
        provenance=lineage.store,
    )

    assert first == second
    assert first.mechanism.kind is MechanismKind.NO_TRANSFER_CONTROL
    assert first.contributions == (contribution,)
    assert first.contribution_count == first.abstention_count == 1
    assert first.transfer_count == first.total_amount_units == 0
    assert first.proposals[0].status is RewardStatus.ABSTAIN
    with pytest.raises(MalformedInputError, match="totals must be zero"):
        replace(first, transfer_count=False)
    with pytest.raises(MalformedInputError, match="contribution_count"):
        replace(first, contribution_count=True)


def test_simulation_rejects_replay_and_resource_exhaustion(lineage: Lineage) -> None:
    contribution, _, _, coordinator = _contribution(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
    )
    mechanism = define_no_transfer_mechanism(
        1,
        1,
        economics_activity(
            lineage,
            EconomicsAction.DEFINE_MECHANISM,
            coordinator,
            "bounded-mechanism",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    activity = economics_activity(
        lineage, EconomicsAction.SIMULATE, coordinator, "bounded-simulation"
    )
    with pytest.raises(ResourceLimitError):
        simulate(
            (contribution, replace(contribution, id=Id(IdKind.RESULT, "second"))),
            mechanism,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(AdversarialInputError, match="counted twice"):
        simulate(
            (contribution, contribution),
            replace(mechanism, max_events=2),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )


def test_authorization_identity_and_provenance_fail_closed(lineage: Lineage) -> None:
    outcome, _, author = outcome_with_reviews(
        lineage, (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS)
    )
    coordinator = agent(lineage, "economics-coordinator")
    activity = economics_activity(
        lineage,
        EconomicsAction.RECORD_CONTRIBUTION,
        coordinator,
        "failures",
    )
    with pytest.raises(AuthorizationError):
        record_contribution(
            outcome,
            author,
            activity,
            authority=Authority(allow=False),
            provenance=lineage.store,
        )
    with pytest.raises(MalformedInputError, match="decisions must be bool"):
        record_contribution(
            outcome,
            author,
            activity,
            authority=Authority(malformed=True),
            provenance=lineage.store,
        )
    with pytest.raises(MalformedInputError, match="distinct from every input"):
        record_contribution(
            outcome,
            author,
            replace(activity, provenance=outcome.provenance),
            authority=Authority(),
            provenance=lineage.store,
        )
    outsider = agent(lineage, "outsider")
    with pytest.raises(AdversarialInputError, match="exact author"):
        record_contribution(
            outcome,
            outsider,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    missing = replace(
        outcome,
        provenance=lineage.ref("not-appended-before-removal"),
    )
    lineage.store._anchors.pop(missing.provenance.record)
    with pytest.raises(MissingProvenanceError):
        record_contribution(
            missing,
            author,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )


def test_wrong_action_and_future_method_version_are_typed_failures(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "economics-coordinator")
    wrong = economics_activity(
        lineage, EconomicsAction.SIMULATE, coordinator, "wrong-action"
    )
    with pytest.raises(MalformedInputError, match="define_mechanism"):
        define_no_transfer_mechanism(
            1,
            1,
            wrong,
            authority=Authority(),
            provenance=lineage.store,
        )

    contribution, _, _, _ = _contribution(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
    )
    mechanism = _mechanism(lineage, coordinator)
    proposal_activity = economics_activity(
        lineage, EconomicsAction.PROPOSE_REWARD, coordinator, "future-contribution"
    )
    with pytest.raises(UnsupportedSemanticsError, match="unsupported version"):
        propose_reward(
            replace(contribution, version=Version(2)),
            mechanism,
            proposal_activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    future = economics_activity(
        lineage,
        EconomicsAction.DEFINE_MECHANISM,
        coordinator,
        "future",
        version=Version(2),
    )
    with pytest.raises(UnsupportedSemanticsError, match=r"version 1\.0\.0"):
        define_no_transfer_mechanism(
            1,
            1,
            future,
            authority=Authority(),
            provenance=lineage.store,
        )


def test_mechanism_rejects_non_integer_seed_and_oversized_limit(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "economics-coordinator")
    activity = economics_activity(
        lineage, EconomicsAction.DEFINE_MECHANISM, coordinator, "bad-mechanism"
    )
    with pytest.raises(MalformedInputError):
        define_no_transfer_mechanism(
            True,
            1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(ResourceLimitError):
        define_no_transfer_mechanism(
            1,
            10_001,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(ResourceLimitError, match="seed must be within"):
        define_no_transfer_mechanism(
            1 << 63,
            1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(ResourceLimitError, match="seed must be within"):
        define_no_transfer_mechanism(
            -1,
            1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    mechanism = define_no_transfer_mechanism(
        1,
        1,
        economics_activity(
            lineage,
            EconomicsAction.DEFINE_MECHANISM,
            coordinator,
            "valid-mechanism",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    with pytest.raises(MalformedInputError, match="budget must be zero"):
        replace(mechanism, budget_units=False)
    with pytest.raises(ResourceLimitError, match=r"MechanismSpec\.seed"):
        replace(mechanism, seed=1 << 63)


def test_authorization_error_uses_shared_core_error_taxonomy() -> None:
    assert issubclass(AuthorizationError, CoreError)
