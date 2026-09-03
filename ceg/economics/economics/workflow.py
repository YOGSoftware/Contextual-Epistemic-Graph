"""Authorized contribution, reward-proposal, and simulation workflows."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)
from provenance import AgentRef, ProvenanceAnchor
from reputation import EstimateStatus, ReliabilityEstimate
from validation import Outcome

from ._validation import validate_seed
from .domain import (
    ContributionEvent,
    ContributionKind,
    EconomicsAction,
    EconomicsActivity,
    MechanismKind,
    MechanismSpec,
    RewardProposal,
    RewardStatus,
    SimulationResult,
    derive_reward_reasons,
)
from .errors import AuthorizationError
from .ports import AuthorizationPort, ProvenanceResolver
from .uncertainty import Uncertainty

__all__ = [
    "define_no_transfer_mechanism",
    "propose_reward",
    "record_contribution",
    "simulate",
]

METHOD_VERSION = Version(1)


def _digest(prefix: str, *parts: object, kind: IdKind) -> Id:
    digest = hashlib.sha256(repr(parts).encode("utf-8")).hexdigest()
    return Id(kind, f"economics-{prefix}:{digest}")


def _require_activity(activity: EconomicsActivity, action: EconomicsAction) -> None:
    if not isinstance(activity, EconomicsActivity):
        raise MalformedInputError("activity must be an EconomicsActivity")
    if activity.action is not action:
        raise MalformedInputError(
            f"{action.value} requires a matching economics activity"
        )
    if activity.version != METHOD_VERSION:
        raise UnsupportedSemanticsError(
            f"economics v1 supports method version {METHOD_VERSION} only"
        )


def _require_v1_record(record: ContributionEvent | MechanismSpec) -> None:
    if record.version != METHOD_VERSION:
        raise UnsupportedSemanticsError(
            f"economics input {record.id}@{record.version} uses an unsupported version"
        )


def _authorize(
    authority: AuthorizationPort,
    activity: EconomicsActivity,
    subject: Id,
) -> None:
    allows = getattr(authority, "allows", None)
    if not callable(allows):
        raise MalformedInputError("authority must implement AuthorizationPort")
    decision = allows(activity.actor, activity.action, subject)
    if not isinstance(decision, bool):
        raise MalformedInputError("authorization decisions must be bool")
    if not decision:
        raise AuthorizationError(
            f"actor {activity.actor.agent} is not authorized for "
            f"{activity.action.value}"
        )


def _resolve_anchors(
    resolver: ProvenanceResolver,
    refs: Iterable[ProvenanceRef],
) -> tuple[ProvenanceRef, ...]:
    unique = tuple(dict.fromkeys(refs))
    latest_anchor = getattr(resolver, "latest_anchor", None)
    if not callable(latest_anchor):
        raise MalformedInputError("provenance must implement ProvenanceResolver")
    for reference in unique:
        if not isinstance(reference, ProvenanceRef):
            raise MissingProvenanceError("economics input has malformed provenance")
        anchor = latest_anchor(reference.record)
        if anchor is None:
            raise MissingProvenanceError(
                f"unresolved provenance anchor: {reference.record}"
            )
        if not isinstance(anchor, ProvenanceAnchor) or anchor.id != reference.record:
            raise MalformedInputError("provenance resolver returned the wrong anchor")
    return unique


def _resolve_agent(resolver: ProvenanceResolver, agent: AgentRef) -> None:
    resolve_agent = getattr(resolver, "agent", None)
    if not callable(resolve_agent):
        raise MalformedInputError("provenance must resolve exact agent revisions")
    recorded = resolve_agent(agent.id, agent.version)
    if recorded is None:
        raise MissingProvenanceError(
            f"unrecorded agent revision: {agent.id}@{agent.version}"
        )
    if recorded != agent:
        raise MalformedInputError(
            f"agent revision does not match lineage: {agent.id}@{agent.version}"
        )


def _prepare(
    *,
    activity: EconomicsActivity,
    action: EconomicsAction,
    subject: AgentRef,
    authority: AuthorizationPort,
    resolver: ProvenanceResolver,
    input_refs: Iterable[ProvenanceRef],
) -> None:
    _require_activity(activity, action)
    _authorize(authority, activity, subject.agent)
    inputs = tuple(input_refs)
    _resolve_anchors(
        resolver,
        (activity.provenance, activity.actor.provenance, subject.provenance, *inputs),
    )
    if activity.provenance in inputs or activity.provenance == subject.provenance:
        raise MalformedInputError(
            "economics activity provenance must be distinct from every input"
        )
    _resolve_agent(resolver, activity.actor)
    _resolve_agent(resolver, subject)


def record_contribution(
    outcome: Outcome,
    contributor: AgentRef,
    activity: EconomicsActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> ContributionEvent:
    """Record exact authorship of a validated submission without valuing it."""

    if not isinstance(outcome, Outcome):
        raise MalformedInputError("outcome must be a validation Outcome")
    if not isinstance(contributor, AgentRef):
        raise MalformedInputError("contributor must be an AgentRef")
    if contributor not in outcome.submission.authors:
        raise AdversarialInputError(
            "contributor must be an exact author of the validated submission"
        )
    candidate = outcome.submission.candidate
    _prepare(
        activity=activity,
        action=EconomicsAction.RECORD_CONTRIBUTION,
        subject=contributor,
        authority=authority,
        resolver=provenance,
        input_refs=(
            outcome.provenance,
            outcome.submission.provenance,
            candidate.provenance,
            candidate.context.provenance,
            *(author.provenance for author in outcome.submission.authors),
        ),
    )
    return ContributionEvent(
        id=_digest(
            "contribution",
            activity.id,
            activity.version,
            outcome.id,
            outcome.version,
            contributor.id,
            contributor.version,
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "authorship and procedural validation do not establish claim truth, "
            "social value, or reward entitlement"
        ),
        contributor=contributor,
        kind=ContributionKind.VALIDATED_SUBMISSION,
        outcome=outcome,
        activity=activity.id,
        method=activity.method,
    )


def define_no_transfer_mechanism(
    seed: int,
    max_events: int,
    activity: EconomicsActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> MechanismSpec:
    """Define the reversible no-token/no-transfer comparison baseline."""

    validate_seed(seed)
    if (
        isinstance(max_events, bool)
        or not isinstance(max_events, int)
        or not 1 <= max_events <= 10_000
    ):
        raise ResourceLimitError("max_events must be within [1, 10000]")
    _prepare(
        activity=activity,
        action=EconomicsAction.DEFINE_MECHANISM,
        subject=activity.actor,
        authority=authority,
        resolver=provenance,
        input_refs=(),
    )
    return MechanismSpec(
        id=_digest(
            "mechanism",
            activity.id,
            activity.version,
            MechanismKind.NO_TRANSFER_CONTROL,
            seed,
            max_events,
            kind=IdKind.PROPOSAL,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "this is a comparison control, not evidence of incentive compatibility "
            "or production readiness"
        ),
        kind=MechanismKind.NO_TRANSFER_CONTROL,
        budget_units=0,
        asset=None,
        seed=seed,
        max_events=max_events,
        activity=activity.id,
        method=activity.method,
    )


def propose_reward(
    contribution: ContributionEvent,
    mechanism: MechanismSpec,
    activity: EconomicsActivity,
    *,
    reputation: ReliabilityEstimate | None = None,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> RewardProposal:
    """Emit a reasoned abstention; never execute or authorize a transfer."""

    if not isinstance(contribution, ContributionEvent):
        raise MalformedInputError("contribution must be a ContributionEvent")
    if not isinstance(mechanism, MechanismSpec):
        raise MalformedInputError("mechanism must be a MechanismSpec")
    _require_v1_record(contribution)
    _require_v1_record(mechanism)
    refs = [contribution.provenance, mechanism.provenance]
    if reputation is not None:
        if not isinstance(reputation, ReliabilityEstimate):
            raise MalformedInputError(
                "reputation must be a ReliabilityEstimate or None"
            )
        if reputation.subject != contribution.contributor:
            raise AdversarialInputError(
                "reputation must scope the exact contribution author"
            )
        if reputation.status is not EstimateStatus.ABSTAIN:
            raise UnsupportedSemanticsError(
                "v1 accepts only the upstream abstaining reputation contract"
            )
        refs.extend((reputation.provenance, reputation.profile.provenance))
    _prepare(
        activity=activity,
        action=EconomicsAction.PROPOSE_REWARD,
        subject=contribution.contributor,
        authority=authority,
        resolver=provenance,
        input_refs=refs,
    )
    reputation_status = reputation.status if reputation is not None else None
    return RewardProposal(
        id=_digest(
            "reward",
            activity.id,
            activity.version,
            contribution.id,
            contribution.version,
            mechanism.id,
            mechanism.version,
            ((reputation.id, reputation.version) if reputation is not None else None),
            kind=IdKind.PROPOSAL,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "no independently resolved contextual value contract supports an "
            "amount, asset, or entitlement"
        ),
        contribution=contribution,
        mechanism=mechanism,
        reputation=reputation,
        status=RewardStatus.ABSTAIN,
        reasons=derive_reward_reasons(
            contribution.outcome.status,
            reputation_status,
        ),
        amount_units=None,
        asset=None,
        activity=activity.id,
        method=activity.method,
    )


def simulate(
    contributions: tuple[ContributionEvent, ...],
    mechanism: MechanismSpec,
    activity: EconomicsActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> SimulationResult:
    """Apply the no-transfer control to unique events deterministically."""

    if not isinstance(mechanism, MechanismSpec):
        raise MalformedInputError("mechanism must be a MechanismSpec")
    if not isinstance(contributions, tuple) or not all(
        isinstance(item, ContributionEvent) for item in contributions
    ):
        raise MalformedInputError("contributions must contain ContributionEvent values")
    if len(contributions) > mechanism.max_events:
        raise ResourceLimitError("simulation exceeds mechanism event limit")
    if len({item.id for item in contributions}) != len(contributions):
        raise AdversarialInputError(
            "replayed contribution identities cannot be counted twice"
        )
    _require_v1_record(mechanism)
    for contribution in contributions:
        _require_v1_record(contribution)
    _prepare(
        activity=activity,
        action=EconomicsAction.SIMULATE,
        subject=activity.actor,
        authority=authority,
        resolver=provenance,
        input_refs=(
            mechanism.provenance,
            *(item.provenance for item in contributions),
        ),
    )
    proposals = tuple(
        RewardProposal(
            id=_digest(
                "simulation-reward",
                activity.id,
                activity.version,
                item.id,
                item.version,
                mechanism.id,
                mechanism.version,
                kind=IdKind.PROPOSAL,
            ),
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            uncertainty=Uncertainty(
                "the no-transfer control intentionally leaves reward value unknown"
            ),
            contribution=item,
            mechanism=mechanism,
            reputation=None,
            status=RewardStatus.ABSTAIN,
            reasons=derive_reward_reasons(item.outcome.status, None),
            amount_units=None,
            asset=None,
            activity=activity.id,
            method=activity.method,
        )
        for item in contributions
    )
    return SimulationResult(
        id=_digest(
            "simulation",
            activity.id,
            activity.version,
            mechanism.id,
            mechanism.version,
            tuple((item.id, item.version) for item in contributions),
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "the control measures contract behavior only, not welfare, fairness, "
            "incentive compatibility, or epistemic improvement"
        ),
        mechanism=mechanism,
        contributions=contributions,
        proposals=proposals,
        contribution_count=len(contributions),
        abstention_count=len(proposals),
        transfer_count=0,
        total_amount_units=0,
        activity=activity.id,
        method=activity.method,
    )
