"""Immutable records for the simulation-first economics boundary.

The bounded v1 method is an explicit no-transfer control. It records exact
validated contributions and can explain why a reward decision abstains, but it
does not infer truth, social value, entitlement, or a payment amount.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from core import Id, IdKind, MalformedInputError, ResourceLimitError
from provenance import AgentRef
from reputation import EstimateStatus, ReliabilityEstimate
from validation import Outcome, OutcomeStatus

from ._validation import validate_seed, validate_text
from .object import EconomicsObject

__all__ = [
    "ContributionEvent",
    "ContributionKind",
    "EconomicsAction",
    "EconomicsActivity",
    "MechanismKind",
    "MechanismSpec",
    "RewardProposal",
    "RewardReason",
    "RewardStatus",
    "SimulationResult",
]

MAX_EVENTS = 10_000
MAX_METHOD_LENGTH = 256


class EconomicsAction(Enum):
    RECORD_CONTRIBUTION = "record_contribution"
    DEFINE_MECHANISM = "define_mechanism"
    PROPOSE_REWARD = "propose_reward"
    SIMULATE = "simulate"


class ContributionKind(Enum):
    VALIDATED_SUBMISSION = "validated_submission"


class MechanismKind(Enum):
    NO_TRANSFER_CONTROL = "no_transfer_control"


class RewardStatus(Enum):
    ABSTAIN = "abstain"


class RewardReason(Enum):
    PROCEDURAL_OUTCOME_IS_NOT_TRUTH = "procedural_outcome_is_not_truth"
    UNRESOLVED_VALIDATION = "unresolved_validation"
    NO_INDEPENDENT_VALUE_EVIDENCE = "no_independent_value_evidence"
    REPUTATION_ABSTAINS = "reputation_abstains"


@dataclass(frozen=True, kw_only=True)
class EconomicsActivity(EconomicsObject):
    action: EconomicsAction
    method: str
    actor: AgentRef

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("EconomicsActivity.id must be ACTIVITY-kind")
        if not isinstance(self.action, EconomicsAction):
            raise MalformedInputError(
                "EconomicsActivity.action must be an EconomicsAction"
            )
        validate_text(
            self.method,
            owner="EconomicsActivity.method",
            limit=MAX_METHOD_LENGTH,
        )
        if not isinstance(self.actor, AgentRef):
            raise MalformedInputError("EconomicsActivity.actor must be an AgentRef")
        if self.provenance == self.actor.provenance:
            raise MalformedInputError(
                "economics activity provenance must be distinct from actor provenance"
            )


@dataclass(frozen=True, kw_only=True)
class ContributionEvent(EconomicsObject):
    """One contributor's attribution to an exact procedural outcome.

    The complete :class:`validation.Outcome` remains embedded so candidate
    context, evidence, reasoning, review distribution, dissent, and appeals are
    not flattened at the economics boundary.
    """

    contributor: AgentRef
    kind: ContributionKind
    outcome: Outcome = field(repr=False)
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("ContributionEvent.id must be RESULT-kind")
        if not isinstance(self.contributor, AgentRef):
            raise MalformedInputError(
                "ContributionEvent.contributor must be an AgentRef"
            )
        if self.kind is not ContributionKind.VALIDATED_SUBMISSION:
            raise MalformedInputError(
                "v1 supports only validated-submission contribution events"
            )
        if not isinstance(self.outcome, Outcome):
            raise MalformedInputError("ContributionEvent.outcome must be an Outcome")
        if self.contributor not in self.outcome.submission.authors:
            raise MalformedInputError(
                "ContributionEvent contributor must be an exact submission author"
            )
        _validate_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError(
                "ContributionEvent requires uncertainty about value and truth"
            )


@dataclass(frozen=True, kw_only=True)
class MechanismSpec(EconomicsObject):
    """Versioned specification for the explicit no-transfer control."""

    kind: MechanismKind
    budget_units: int
    asset: str | None
    seed: int
    max_events: int
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("MechanismSpec.id must be PROPOSAL-kind")
        if self.kind is not MechanismKind.NO_TRANSFER_CONTROL:
            raise MalformedInputError("v1 supports only the no-transfer control")
        if (
            isinstance(self.budget_units, bool)
            or not isinstance(self.budget_units, int)
            or self.budget_units != 0
        ):
            raise MalformedInputError("no-transfer control budget must be zero")
        if self.asset is not None:
            raise MalformedInputError("no-transfer control cannot name an asset")
        validate_seed(self.seed, owner="MechanismSpec.seed")
        if (
            isinstance(self.max_events, bool)
            or not isinstance(self.max_events, int)
            or not 1 <= self.max_events <= MAX_EVENTS
        ):
            raise MalformedInputError(
                f"MechanismSpec.max_events must be within [1, {MAX_EVENTS}]"
            )
        _validate_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("MechanismSpec requires explicit uncertainty")


@dataclass(frozen=True, kw_only=True)
class RewardProposal(EconomicsObject):
    """Auditable abstention over one exact contribution and mechanism."""

    contribution: ContributionEvent
    mechanism: MechanismSpec
    reputation: ReliabilityEstimate | None = field(repr=False)
    status: RewardStatus
    reasons: tuple[RewardReason, ...]
    amount_units: int | None
    asset: str | None
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("RewardProposal.id must be PROPOSAL-kind")
        if not isinstance(self.contribution, ContributionEvent):
            raise MalformedInputError(
                "RewardProposal.contribution must be a ContributionEvent"
            )
        if not isinstance(self.mechanism, MechanismSpec):
            raise MalformedInputError(
                "RewardProposal.mechanism must be a MechanismSpec"
            )
        if self.reputation is not None:
            if not isinstance(self.reputation, ReliabilityEstimate):
                raise MalformedInputError(
                    "RewardProposal.reputation must be ReliabilityEstimate or None"
                )
            if self.reputation.subject != self.contribution.contributor:
                raise MalformedInputError(
                    "RewardProposal reputation must scope the exact contributor"
                )
            if self.reputation.status is not EstimateStatus.ABSTAIN:
                raise MalformedInputError(
                    "v1 accepts only the upstream abstaining reputation contract"
                )
        if self.status is not RewardStatus.ABSTAIN:
            raise MalformedInputError("v1 reward proposals must abstain")
        expected_reasons = derive_reward_reasons(
            self.contribution.outcome.status,
            self.reputation.status if self.reputation is not None else None,
        )
        if self.reasons != expected_reasons:
            raise MalformedInputError(
                "RewardProposal.reasons must be deterministically derived"
            )
        if self.amount_units is not None or self.asset is not None:
            raise MalformedInputError(
                "abstaining reward proposals cannot name an amount or asset"
            )
        _validate_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("abstaining proposals require uncertainty")


@dataclass(frozen=True, kw_only=True)
class SimulationResult(EconomicsObject):
    """Deterministic result of applying one mechanism to unique events."""

    mechanism: MechanismSpec
    contributions: tuple[ContributionEvent, ...]
    proposals: tuple[RewardProposal, ...]
    contribution_count: int
    abstention_count: int
    transfer_count: int
    total_amount_units: int
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("SimulationResult.id must be RESULT-kind")
        if not isinstance(self.mechanism, MechanismSpec):
            raise MalformedInputError(
                "SimulationResult.mechanism must be a MechanismSpec"
            )
        if not isinstance(self.contributions, tuple) or not all(
            isinstance(item, ContributionEvent) for item in self.contributions
        ):
            raise MalformedInputError(
                "SimulationResult.contributions must contain ContributionEvent values"
            )
        if len(self.contributions) > self.mechanism.max_events:
            raise ResourceLimitError("simulation exceeds mechanism event limit")
        if len({item.id for item in self.contributions}) != len(self.contributions):
            raise MalformedInputError(
                "SimulationResult contributions must have unique identities"
            )
        if not isinstance(self.proposals, tuple) or not all(
            isinstance(item, RewardProposal) for item in self.proposals
        ):
            raise MalformedInputError(
                "SimulationResult.proposals must contain RewardProposal values"
            )
        if tuple(item.contribution for item in self.proposals) != self.contributions:
            raise MalformedInputError(
                "SimulationResult proposals must preserve contribution order"
            )
        if any(item.mechanism != self.mechanism for item in self.proposals):
            raise MalformedInputError(
                "SimulationResult proposals must use the exact mechanism"
            )
        if (
            isinstance(self.contribution_count, bool)
            or not isinstance(self.contribution_count, int)
            or self.contribution_count != len(self.contributions)
        ):
            raise MalformedInputError("contribution_count must be derived")
        if (
            isinstance(self.abstention_count, bool)
            or not isinstance(self.abstention_count, int)
            or self.abstention_count != len(self.proposals)
        ):
            raise MalformedInputError("abstention_count must be derived")
        if any(
            isinstance(value, bool) or not isinstance(value, int) or value != 0
            for value in (self.transfer_count, self.total_amount_units)
        ):
            raise MalformedInputError("no-transfer simulation totals must be zero")
        _validate_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("SimulationResult requires uncertainty")


def derive_reward_reasons(
    outcome_status: OutcomeStatus,
    reputation_status: EstimateStatus | None,
) -> tuple[RewardReason, ...]:
    """Classify why v1 must abstain without assigning truth or value."""

    if not isinstance(outcome_status, OutcomeStatus):
        raise MalformedInputError("outcome_status must be an OutcomeStatus")
    if reputation_status is not None and not isinstance(
        reputation_status, EstimateStatus
    ):
        raise MalformedInputError("reputation_status must be an EstimateStatus or None")
    reasons = [RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH]
    if outcome_status in (OutcomeStatus.CONTESTED, OutcomeStatus.ABSTAIN):
        reasons.append(RewardReason.UNRESOLVED_VALIDATION)
    reasons.append(RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE)
    if reputation_status is EstimateStatus.ABSTAIN:
        reasons.append(RewardReason.REPUTATION_ABSTAINS)
    return tuple(reasons)


def _validate_activity(activity: Id, method: str) -> None:
    if not isinstance(activity, Id) or activity.kind is not IdKind.ACTIVITY:
        raise MalformedInputError("economics result activity must be ACTIVITY-kind")
    validate_text(method, owner="economics result method", limit=MAX_METHOD_LENGTH)
