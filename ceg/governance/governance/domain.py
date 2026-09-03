"""Immutable records for the conservative governance v1 boundary.

The baseline records proposals, votes, policy, decisions, and appeal routes but
does not invent an automatic ratification rule or treasury execution authority.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version
from economics import (
    ContributionEvent,
    MechanismSpec,
    RewardProposal,
    SimulationResult,
)
from provenance import AgentRef
from reputation import EstimateStatus, ReliabilityEstimate
from validation import Appeal, Outcome, OutcomeStatus

from ._validation import validate_bounded_int, validate_text
from .object import GovernanceObject

__all__ = [
    "AppealDestination",
    "AppealRoute",
    "Decision",
    "DecisionReason",
    "DecisionStatus",
    "GovernanceAction",
    "GovernanceActivity",
    "GovernanceConflict",
    "GovernanceSignal",
    "PolicyRule",
    "PolicyStatus",
    "PolicyVersion",
    "Proposal",
    "ProposalKind",
    "RouteReason",
    "RouteStatus",
    "VoteChoice",
    "VoteRecord",
    "derive_decision_reasons",
    "derive_governance_signals",
]

MAX_ITEMS = 1_000
MAX_VOTES = 10_000
MAX_TEXT_LENGTH = 8_192
MAX_METHOD_LENGTH = 256
MAX_TIMELOCK_SECONDS = 31_536_000

EconomicInput = ContributionEvent | MechanismSpec | RewardProposal | SimulationResult
ECONOMIC_TYPES = (ContributionEvent, MechanismSpec, RewardProposal, SimulationResult)


class GovernanceAction(Enum):
    PUBLISH_POLICY = "publish_policy"
    SUBMIT_PROPOSAL = "submit_proposal"
    RECORD_VOTE = "record_vote"
    DECIDE = "decide"
    ROUTE_APPEAL = "route_appeal"


class ProposalKind(Enum):
    PROTOCOL = "protocol"
    ONTOLOGY = "ontology"
    TREASURY = "treasury"
    DISPUTE = "dispute"


class VoteChoice(Enum):
    SUPPORT = "support"
    OPPOSE = "oppose"
    ABSTAIN = "abstain"


class GovernanceConflict(Enum):
    FINANCIAL = "financial"
    PERSONAL = "personal"
    ROLE = "role"
    DELEGATION = "delegation"


class PolicyRule(Enum):
    MANUAL_RATIFICATION = "manual_ratification"


class PolicyStatus(Enum):
    ACTIVE = "active"


class GovernanceSignal(Enum):
    PROCEDURAL_VALIDATION_ONLY = "procedural_validation_only"
    UNRESOLVED_VALIDATION = "unresolved_validation"
    REPUTATION_ABSTAINS = "reputation_abstains"
    ECONOMICS_NO_TRANSFER = "economics_no_transfer"
    DISCLOSED_CONFLICT = "disclosed_conflict"
    NO_ELIGIBLE_VOTES = "no_eligible_votes"


class DecisionStatus(Enum):
    DEFERRED = "deferred"


class DecisionReason(Enum):
    MANUAL_RATIFICATION_REQUIRED = "manual_ratification_required"
    PROCEDURAL_OUTCOME_IS_NOT_TRUTH = "procedural_outcome_is_not_truth"
    UNRESOLVED_VALIDATION = "unresolved_validation"
    REPUTATION_IS_NON_NUMERIC = "reputation_is_non_numeric"
    ECONOMICS_PROVIDES_NO_TRANSFER = "economics_provides_no_transfer"
    DISCLOSED_CONFLICTS_EXCLUDED = "disclosed_conflicts_excluded"
    NO_ELIGIBLE_VOTES = "no_eligible_votes"
    ONTOLOGY_COMPATIBILITY_REVIEW_REQUIRED = "ontology_compatibility_review_required"
    TREASURY_EXECUTION_UNAVAILABLE = "treasury_execution_unavailable"
    DISPUTE_REQUIRES_SEPARATE_ROUTE = "dispute_requires_separate_route"


class AppealDestination(Enum):
    VALIDATION = "validation"
    GOVERNANCE_REVIEW = "governance_review"


class RouteStatus(Enum):
    PENDING = "pending"


class RouteReason(Enum):
    VALIDATION_PROCEDURE = "validation_procedure"
    GOVERNANCE_PROCEDURE = "governance_procedure"


@dataclass(frozen=True, kw_only=True)
class GovernanceActivity(GovernanceObject):
    action: GovernanceAction
    method: str
    actor: AgentRef

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("GovernanceActivity.id must be ACTIVITY-kind")
        if not isinstance(self.action, GovernanceAction):
            raise MalformedInputError(
                "GovernanceActivity.action must be a GovernanceAction"
            )
        validate_text(
            self.method,
            owner="GovernanceActivity.method",
            limit=MAX_METHOD_LENGTH,
        )
        if not isinstance(self.actor, AgentRef):
            raise MalformedInputError("GovernanceActivity.actor must be an AgentRef")
        if self.provenance == self.actor.provenance:
            raise MalformedInputError(
                "governance activity provenance must be distinct from actor provenance"
            )


@dataclass(frozen=True, kw_only=True)
class PolicyVersion(GovernanceObject):
    publisher: AgentRef
    rule: PolicyRule
    status: PolicyStatus
    max_votes: int
    timelock_seconds: int
    automatic_execution: bool
    truth_voting: bool
    treasury_execution: bool
    appeals_enabled: bool
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.DECISION:
            raise MalformedInputError("PolicyVersion.id must be DECISION-kind")
        if not isinstance(self.publisher, AgentRef):
            raise MalformedInputError("PolicyVersion.publisher must be an AgentRef")
        if self.rule is not PolicyRule.MANUAL_RATIFICATION:
            raise MalformedInputError("v1 supports only manual ratification")
        if self.status is not PolicyStatus.ACTIVE:
            raise MalformedInputError("v1 policy must be ACTIVE")
        validate_bounded_int(
            self.max_votes,
            owner="PolicyVersion.max_votes",
            minimum=1,
            maximum=MAX_VOTES,
        )
        validate_bounded_int(
            self.timelock_seconds,
            owner="PolicyVersion.timelock_seconds",
            minimum=0,
            maximum=MAX_TIMELOCK_SECONDS,
        )
        for owner, value, expected in (
            ("automatic_execution", self.automatic_execution, False),
            ("truth_voting", self.truth_voting, False),
            ("treasury_execution", self.treasury_execution, False),
            ("appeals_enabled", self.appeals_enabled, True),
        ):
            if not isinstance(value, bool) or value is not expected:
                raise MalformedInputError(
                    f"PolicyVersion.{owner} must be {expected} in v1"
                )
        _validate_result_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("PolicyVersion requires explicit uncertainty")


@dataclass(frozen=True, kw_only=True)
class Proposal(GovernanceObject):
    kind: ProposalKind
    proposer: AgentRef
    target: Id
    target_version: Version
    title: str = field(repr=False)
    rationale: str = field(repr=False)
    policy: PolicyVersion
    validation_outcomes: tuple[Outcome, ...] = field(repr=False)
    reputation_estimates: tuple[ReliabilityEstimate, ...] = field(repr=False)
    economics_inputs: tuple[EconomicInput, ...] = field(repr=False)
    migration_plan: str | None = field(default=None, repr=False)
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("Proposal.id must be PROPOSAL-kind")
        _validate_proposal_fields(
            self.kind,
            self.proposer,
            self.target,
            self.target_version,
            self.title,
            self.rationale,
            self.policy,
            self.validation_outcomes,
            self.reputation_estimates,
            self.economics_inputs,
            self.migration_plan,
        )
        _validate_result_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("Proposal requires explicit uncertainty")


@dataclass(frozen=True, kw_only=True)
class VoteRecord(GovernanceObject):
    proposal: Proposal
    voter: AgentRef
    choice: VoteChoice
    rationale: str = field(repr=False)
    conflicts: tuple[GovernanceConflict, ...]
    eligible: bool
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.REVIEW:
            raise MalformedInputError("VoteRecord.id must be REVIEW-kind")
        _validate_vote_fields(
            self.proposal,
            self.voter,
            self.choice,
            self.rationale,
            self.conflicts,
        )
        if not isinstance(self.eligible, bool) or self.eligible is not (
            not self.conflicts
        ):
            raise MalformedInputError(
                "VoteRecord.eligible must be derived from disclosed conflicts"
            )
        _validate_result_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("VoteRecord requires explicit uncertainty")


@dataclass(frozen=True, kw_only=True)
class Decision(GovernanceObject):
    proposal: Proposal
    decider: AgentRef
    votes: tuple[VoteRecord, ...] = field(repr=False)
    signals: tuple[GovernanceSignal, ...]
    status: DecisionStatus
    reasons: tuple[DecisionReason, ...]
    support_count: int
    oppose_count: int
    abstain_count: int
    excluded_count: int
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.DECISION:
            raise MalformedInputError("Decision.id must be DECISION-kind")
        if not isinstance(self.decider, AgentRef):
            raise MalformedInputError("Decision.decider must be an AgentRef")
        _validate_decision_inputs(self.proposal, self.votes)
        expected_signals = derive_governance_signals(self.proposal, self.votes)
        if self.signals != expected_signals:
            raise MalformedInputError("Decision.signals must be derived")
        if self.status is not DecisionStatus.DEFERRED:
            raise MalformedInputError("v1 decisions must be DEFERRED")
        if self.reasons != derive_decision_reasons(self.proposal.kind, self.signals):
            raise MalformedInputError("Decision.reasons must be derived")
        eligible = tuple(vote for vote in self.votes if vote.eligible)
        expected_counts = (
            sum(vote.choice is VoteChoice.SUPPORT for vote in eligible),
            sum(vote.choice is VoteChoice.OPPOSE for vote in eligible),
            sum(vote.choice is VoteChoice.ABSTAIN for vote in eligible),
            sum(not vote.eligible for vote in self.votes),
        )
        if (
            self.support_count,
            self.oppose_count,
            self.abstain_count,
            self.excluded_count,
        ) != expected_counts:
            raise MalformedInputError("Decision counts must be derived from all votes")
        _validate_result_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("deferred decisions require uncertainty")


@dataclass(frozen=True, kw_only=True)
class AppealRoute(GovernanceObject):
    decision: Decision
    appellant: AgentRef
    validation_appeal: Appeal | None = field(default=None, repr=False)
    destination: AppealDestination
    status: RouteStatus
    reason: RouteReason
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("AppealRoute.id must be RESULT-kind")
        if not isinstance(self.decision, Decision):
            raise MalformedInputError("AppealRoute.decision must be a Decision")
        if not isinstance(self.appellant, AgentRef):
            raise MalformedInputError("AppealRoute.appellant must be an AgentRef")
        expected = _appeal_destination(self.decision, self.validation_appeal)
        if (self.destination, self.reason) != expected:
            raise MalformedInputError(
                "AppealRoute destination/reason must be derived from its appeal"
            )
        if self.status is not RouteStatus.PENDING:
            raise MalformedInputError("v1 appeal routes must remain PENDING")
        _validate_result_activity(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("pending appeal routes require uncertainty")


def _validate_proposal_fields(
    kind: ProposalKind,
    proposer: AgentRef,
    target: Id,
    target_version: Version,
    title: str,
    rationale: str,
    policy: PolicyVersion,
    outcomes: tuple[Outcome, ...],
    estimates: tuple[ReliabilityEstimate, ...],
    economics_inputs: tuple[EconomicInput, ...],
    migration_plan: str | None,
) -> None:
    if not isinstance(kind, ProposalKind):
        raise MalformedInputError("kind must be a ProposalKind")
    if not isinstance(proposer, AgentRef):
        raise MalformedInputError("proposer must be an AgentRef")
    if not isinstance(target, Id):
        raise MalformedInputError("target must be an Id")
    if not isinstance(target_version, Version):
        raise MalformedInputError("target_version must be a Version")
    validate_text(title, owner="Proposal.title", limit=MAX_TEXT_LENGTH)
    validate_text(rationale, owner="Proposal.rationale", limit=MAX_TEXT_LENGTH)
    if not isinstance(policy, PolicyVersion):
        raise MalformedInputError("policy must be a PolicyVersion")
    _validate_record_tuple(outcomes, Outcome, "validation_outcomes")
    _validate_record_tuple(estimates, ReliabilityEstimate, "reputation_estimates")
    _validate_record_tuple(economics_inputs, ECONOMIC_TYPES, "economics_inputs")
    if any(item.status is not EstimateStatus.ABSTAIN for item in estimates):
        raise MalformedInputError(
            "v1 accepts only upstream abstaining reputation estimates"
        )
    if kind is ProposalKind.ONTOLOGY:
        if target.kind not in {
            IdKind.ONTOLOGY_TERM,
            IdKind.ONTOLOGY_CLASS,
            IdKind.ONTOLOGY_PROPERTY,
            IdKind.ONTOLOGY_SHAPE,
            IdKind.ONTOLOGY_MAPPING,
        }:
            raise MalformedInputError(
                "ontology proposals must target an ontology identity"
            )
        if migration_plan is None:
            raise MalformedInputError(
                "ontology proposals require a compatibility migration plan"
            )
        validate_text(
            migration_plan,
            owner="Proposal.migration_plan",
            limit=MAX_TEXT_LENGTH,
        )
    elif migration_plan is not None:
        raise MalformedInputError("migration_plan is specific to ontology proposals")
    if kind is ProposalKind.TREASURY and not any(
        isinstance(item, (MechanismSpec, RewardProposal, SimulationResult))
        for item in economics_inputs
    ):
        raise MalformedInputError(
            "treasury proposals require a mechanism, reward proposal, or simulation"
        )
    if kind is ProposalKind.DISPUTE and not outcomes:
        raise MalformedInputError(
            "dispute proposals require an exact validation outcome"
        )


def _validate_vote_fields(
    proposal: Proposal,
    voter: AgentRef,
    choice: VoteChoice,
    rationale: str,
    conflicts: tuple[GovernanceConflict, ...],
) -> None:
    if not isinstance(proposal, Proposal):
        raise MalformedInputError("proposal must be a Proposal")
    if not isinstance(voter, AgentRef):
        raise MalformedInputError("voter must be an AgentRef")
    if not isinstance(choice, VoteChoice):
        raise MalformedInputError("choice must be a VoteChoice")
    validate_text(rationale, owner="VoteRecord.rationale", limit=MAX_TEXT_LENGTH)
    if not isinstance(conflicts, tuple) or not all(
        isinstance(item, GovernanceConflict) for item in conflicts
    ):
        raise MalformedInputError(
            "conflicts must be a tuple of GovernanceConflict values"
        )
    if len(conflicts) > len(GovernanceConflict):
        raise ResourceLimitError("conflicts exceed the supported categories")
    if len(set(conflicts)) != len(conflicts):
        raise MalformedInputError("conflicts must be unique")
    if tuple(sorted(conflicts, key=lambda item: item.value)) != conflicts:
        raise MalformedInputError("conflicts must be canonically ordered")


def _validate_decision_inputs(
    proposal: Proposal, votes: tuple[VoteRecord, ...]
) -> None:
    if not isinstance(proposal, Proposal):
        raise MalformedInputError("proposal must be a Proposal")
    if not isinstance(votes, tuple):
        raise MalformedInputError("votes must contain VoteRecord values")
    if len(votes) > proposal.policy.max_votes:
        raise ResourceLimitError("votes exceed the proposal policy limit")
    if not all(isinstance(vote, VoteRecord) for vote in votes):
        raise MalformedInputError("votes must contain VoteRecord values")
    if any(vote.proposal != proposal for vote in votes):
        raise MalformedInputError("every vote must reference the exact proposal")
    voter_keys = tuple((vote.voter.id, vote.voter.version) for vote in votes)
    if len(set(voter_keys)) != len(voter_keys):
        raise MalformedInputError("one exact voter revision may vote only once")
    if tuple(sorted(votes, key=_vote_key)) != votes:
        raise MalformedInputError("votes must be in canonical voter order")


def derive_governance_signals(
    proposal: Proposal, votes: tuple[VoteRecord, ...]
) -> tuple[GovernanceSignal, ...]:
    _validate_decision_inputs(proposal, votes)
    signals: list[GovernanceSignal] = []
    if proposal.validation_outcomes:
        signals.append(GovernanceSignal.PROCEDURAL_VALIDATION_ONLY)
    if any(
        outcome.status in (OutcomeStatus.CONTESTED, OutcomeStatus.ABSTAIN)
        for outcome in proposal.validation_outcomes
    ):
        signals.append(GovernanceSignal.UNRESOLVED_VALIDATION)
    if proposal.reputation_estimates:
        signals.append(GovernanceSignal.REPUTATION_ABSTAINS)
    if proposal.economics_inputs:
        signals.append(GovernanceSignal.ECONOMICS_NO_TRANSFER)
    if any(not vote.eligible for vote in votes):
        signals.append(GovernanceSignal.DISCLOSED_CONFLICT)
    if not any(
        vote.eligible and vote.choice is not VoteChoice.ABSTAIN for vote in votes
    ):
        signals.append(GovernanceSignal.NO_ELIGIBLE_VOTES)
    return tuple(signals)


def derive_decision_reasons(
    kind: ProposalKind, signals: tuple[GovernanceSignal, ...]
) -> tuple[DecisionReason, ...]:
    if not isinstance(kind, ProposalKind):
        raise MalformedInputError("kind must be a ProposalKind")
    if not isinstance(signals, tuple):
        raise MalformedInputError("signals must contain GovernanceSignal values")
    if len(signals) > len(GovernanceSignal):
        raise ResourceLimitError("signals exceed the supported categories")
    if not all(isinstance(signal, GovernanceSignal) for signal in signals):
        raise MalformedInputError("signals must contain GovernanceSignal values")
    if len(set(signals)) != len(signals):
        raise MalformedInputError("signals must be unique")
    reasons = [DecisionReason.MANUAL_RATIFICATION_REQUIRED]
    mapping = {
        GovernanceSignal.PROCEDURAL_VALIDATION_ONLY: (
            DecisionReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH
        ),
        GovernanceSignal.UNRESOLVED_VALIDATION: (DecisionReason.UNRESOLVED_VALIDATION),
        GovernanceSignal.REPUTATION_ABSTAINS: (
            DecisionReason.REPUTATION_IS_NON_NUMERIC
        ),
        GovernanceSignal.ECONOMICS_NO_TRANSFER: (
            DecisionReason.ECONOMICS_PROVIDES_NO_TRANSFER
        ),
        GovernanceSignal.DISCLOSED_CONFLICT: (
            DecisionReason.DISCLOSED_CONFLICTS_EXCLUDED
        ),
        GovernanceSignal.NO_ELIGIBLE_VOTES: DecisionReason.NO_ELIGIBLE_VOTES,
    }
    reasons.extend(mapping[signal] for signal in signals)
    kind_reason = {
        ProposalKind.PROTOCOL: None,
        ProposalKind.ONTOLOGY: (DecisionReason.ONTOLOGY_COMPATIBILITY_REVIEW_REQUIRED),
        ProposalKind.TREASURY: DecisionReason.TREASURY_EXECUTION_UNAVAILABLE,
        ProposalKind.DISPUTE: DecisionReason.DISPUTE_REQUIRES_SEPARATE_ROUTE,
    }[kind]
    if kind_reason is not None:
        reasons.append(kind_reason)
    return tuple(reasons)


def _appeal_destination(
    decision: Decision, appeal: Appeal | None
) -> tuple[AppealDestination, RouteReason]:
    if appeal is None:
        return AppealDestination.GOVERNANCE_REVIEW, RouteReason.GOVERNANCE_PROCEDURE
    if not isinstance(appeal, Appeal):
        raise MalformedInputError("validation_appeal must be an Appeal or None")
    if not any(
        appeal.outcome.id == outcome.id and appeal.outcome.version == outcome.version
        for outcome in decision.proposal.validation_outcomes
    ):
        raise MalformedInputError(
            "validation appeal must reference an exact proposal outcome"
        )
    return AppealDestination.VALIDATION, RouteReason.VALIDATION_PROCEDURE


def _validate_record_tuple(
    values: object,
    expected: type[object] | tuple[type[object], ...],
    owner: str,
) -> None:
    if not isinstance(values, tuple):
        raise MalformedInputError(f"{owner} contains invalid records")
    if len(values) > MAX_ITEMS:
        raise ResourceLimitError(f"{owner} exceeds {MAX_ITEMS} records")
    if not all(isinstance(item, expected) for item in values):
        raise MalformedInputError(f"{owner} contains invalid records")
    keys = tuple((item.id, item.version) for item in values)
    if len(set(keys)) != len(keys):
        raise MalformedInputError(f"{owner} must contain unique exact revisions")


def _vote_key(vote: VoteRecord) -> tuple[str, int, int, int]:
    version = vote.voter.version
    return (
        str(vote.voter.id),
        version.major,
        version.minor,
        version.patch,
    )


def _validate_result_activity(activity: Id, method: str) -> None:
    if not isinstance(activity, Id) or activity.kind is not IdKind.ACTIVITY:
        raise MalformedInputError("governance result activity must be ACTIVITY-kind")
    validate_text(method, owner="governance result method", limit=MAX_METHOD_LENGTH)
