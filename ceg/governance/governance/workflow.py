"""Authorized workflows for the conservative governance v1 baseline."""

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
from economics import (
    ContributionEvent,
    MechanismSpec,
    RewardProposal,
    SimulationResult,
)
from provenance import AgentRef, ProvenanceAnchor
from reputation import ReliabilityEstimate
from validation import Appeal, Outcome

from ._validation import validate_bounded_int
from .domain import (
    MAX_TIMELOCK_SECONDS,
    MAX_VOTES,
    AppealRoute,
    Decision,
    DecisionStatus,
    GovernanceAction,
    GovernanceActivity,
    GovernanceConflict,
    PolicyRule,
    PolicyStatus,
    PolicyVersion,
    Proposal,
    ProposalKind,
    RouteStatus,
    VoteChoice,
    VoteRecord,
    _appeal_destination,
    _validate_decision_inputs,
    _validate_proposal_fields,
    _validate_vote_fields,
    derive_decision_reasons,
    derive_governance_signals,
)
from .errors import AuthorizationError
from .ports import AuthorizationPort, ProvenanceResolver
from .uncertainty import Uncertainty

__all__ = [
    "decide",
    "publish_policy",
    "record_vote",
    "route_appeal",
    "submit_proposal",
]

METHOD_VERSION = Version(1)
EconomicInput = ContributionEvent | MechanismSpec | RewardProposal | SimulationResult


def _digest(prefix: str, *parts: object, kind: IdKind) -> Id:
    digest = hashlib.sha256(repr(parts).encode("utf-8")).hexdigest()
    return Id(kind, f"governance-{prefix}:{digest}")


def _require_activity(activity: GovernanceActivity, expected: GovernanceAction) -> None:
    if not isinstance(activity, GovernanceActivity):
        raise MalformedInputError("activity must be a GovernanceActivity")
    if activity.action is not expected:
        raise MalformedInputError(
            f"{expected.value} requires a matching governance activity"
        )
    if activity.version != METHOD_VERSION:
        raise UnsupportedSemanticsError(
            f"governance v1 supports method version {METHOD_VERSION} only"
        )


def _require_v1(record: PolicyVersion | Proposal | VoteRecord | Decision) -> None:
    if record.version != METHOD_VERSION:
        raise UnsupportedSemanticsError(
            f"governance input {record.id}@{record.version} is unsupported"
        )


def _authorize(
    authority: AuthorizationPort,
    activity: GovernanceActivity,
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
            raise MissingProvenanceError("governance input has malformed provenance")
        anchor = latest_anchor(reference.record)
        if anchor is None:
            raise MissingProvenanceError(
                f"unresolved provenance anchor: {reference.record}"
            )
        if not isinstance(anchor, ProvenanceAnchor) or anchor.id != reference.record:
            raise MalformedInputError("provenance resolver returned the wrong anchor")
    return unique


def _resolve_actor(resolver: ProvenanceResolver, actor: AgentRef) -> None:
    resolve_agent = getattr(resolver, "agent", None)
    if not callable(resolve_agent):
        raise MalformedInputError("provenance must resolve exact agent revisions")
    recorded = resolve_agent(actor.id, actor.version)
    if recorded is None:
        raise MissingProvenanceError(
            f"unrecorded agent revision: {actor.id}@{actor.version}"
        )
    if recorded != actor:
        raise AdversarialInputError(
            f"agent revision does not match lineage: {actor.id}@{actor.version}"
        )


def _prepare(
    *,
    activity: GovernanceActivity,
    action: GovernanceAction,
    subject: Id,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
    input_refs: Iterable[ProvenanceRef],
    actors: Iterable[AgentRef] = (),
) -> None:
    _require_activity(activity, action)
    if not isinstance(subject, Id):
        raise MalformedInputError("authorization subject must be an Id")
    inputs = tuple(input_refs)
    _authorize(authority, activity, subject)
    _resolve_anchors(
        provenance,
        (activity.provenance, activity.actor.provenance, *inputs),
    )
    if activity.provenance in inputs:
        raise MalformedInputError(
            "governance activity provenance must be distinct from every input"
        )
    _resolve_actor(provenance, activity.actor)
    for actor in actors:
        if not isinstance(actor, AgentRef):
            raise MalformedInputError("governance actors must be AgentRef values")
        _resolve_actor(provenance, actor)


def publish_policy(
    max_votes: int,
    timelock_seconds: int,
    activity: GovernanceActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> PolicyVersion:
    """Publish the explicit no-automatic-ratification v1 policy."""

    validate_bounded_int(
        max_votes,
        owner="max_votes",
        minimum=1,
        maximum=MAX_VOTES,
    )
    validate_bounded_int(
        timelock_seconds,
        owner="timelock_seconds",
        minimum=0,
        maximum=MAX_TIMELOCK_SECONDS,
    )
    _require_activity(activity, GovernanceAction.PUBLISH_POLICY)
    _prepare(
        activity=activity,
        action=GovernanceAction.PUBLISH_POLICY,
        subject=activity.actor.agent,
        authority=authority,
        provenance=provenance,
        input_refs=(),
    )
    return PolicyVersion(
        id=_digest(
            "policy",
            activity.id,
            activity.version,
            max_votes,
            timelock_seconds,
            kind=IdKind.DECISION,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "v1 records deliberation but has no ratified automatic decision rule"
        ),
        publisher=activity.actor,
        rule=PolicyRule.MANUAL_RATIFICATION,
        status=PolicyStatus.ACTIVE,
        max_votes=max_votes,
        timelock_seconds=timelock_seconds,
        automatic_execution=False,
        truth_voting=False,
        treasury_execution=False,
        appeals_enabled=True,
        activity=activity.id,
        method=activity.method,
    )


def submit_proposal(
    kind: ProposalKind,
    target: Id,
    target_version: Version,
    title: str,
    rationale: str,
    policy: PolicyVersion,
    activity: GovernanceActivity,
    *,
    validation_outcomes: tuple[Outcome, ...] = (),
    reputation_estimates: tuple[ReliabilityEstimate, ...] = (),
    economics_inputs: tuple[EconomicInput, ...] = (),
    migration_plan: str | None = None,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Proposal:
    """Record a proposal without treating it as adopted or true."""

    _require_activity(activity, GovernanceAction.SUBMIT_PROPOSAL)
    proposer = activity.actor
    _validate_proposal_fields(
        kind,
        proposer,
        target,
        target_version,
        title,
        rationale,
        policy,
        validation_outcomes,
        reputation_estimates,
        economics_inputs,
        migration_plan,
    )
    _require_v1(policy)
    refs = _proposal_input_refs(
        policy,
        validation_outcomes,
        reputation_estimates,
        economics_inputs,
    )
    _prepare(
        activity=activity,
        action=GovernanceAction.SUBMIT_PROPOSAL,
        subject=target,
        authority=authority,
        provenance=provenance,
        input_refs=refs,
    )
    return Proposal(
        id=_digest(
            "proposal",
            activity.id,
            activity.version,
            kind,
            target,
            target_version,
            policy.id,
            policy.version,
            tuple((item.id, item.version) for item in validation_outcomes),
            tuple((item.id, item.version) for item in reputation_estimates),
            tuple((item.id, item.version) for item in economics_inputs),
            title,
            rationale,
            migration_plan,
            kind=IdKind.PROPOSAL,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "submission records a requested governance change, not adoption or truth"
        ),
        kind=kind,
        proposer=activity.actor,
        target=target,
        target_version=target_version,
        title=title,
        rationale=rationale,
        policy=policy,
        validation_outcomes=validation_outcomes,
        reputation_estimates=reputation_estimates,
        economics_inputs=economics_inputs,
        migration_plan=migration_plan,
        activity=activity.id,
        method=activity.method,
    )


def record_vote(
    proposal: Proposal,
    choice: VoteChoice,
    rationale: str,
    conflicts: tuple[GovernanceConflict, ...],
    activity: GovernanceActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> VoteRecord:
    """Record one equal, non-transferable ballot and visible exclusions."""

    _require_activity(activity, GovernanceAction.RECORD_VOTE)
    voter = activity.actor
    if not isinstance(conflicts, tuple):
        raise MalformedInputError("conflicts must be a tuple")
    if len(conflicts) > len(GovernanceConflict):
        raise ResourceLimitError("conflicts exceed the supported categories")
    if not all(isinstance(item, GovernanceConflict) for item in conflicts):
        raise MalformedInputError("conflicts must contain GovernanceConflict values")
    if len(set(conflicts)) != len(conflicts):
        raise MalformedInputError("conflicts must be unique")
    canonical_conflicts = tuple(sorted(conflicts, key=lambda item: item.value))
    _validate_vote_fields(
        proposal,
        voter,
        choice,
        rationale,
        canonical_conflicts,
    )
    _require_v1(proposal)
    _prepare(
        activity=activity,
        action=GovernanceAction.RECORD_VOTE,
        subject=proposal.id,
        authority=authority,
        provenance=provenance,
        input_refs=(proposal.provenance, proposal.policy.provenance),
    )
    return VoteRecord(
        id=_digest(
            "vote",
            activity.id,
            activity.version,
            proposal.id,
            proposal.version,
            activity.actor.id,
            activity.actor.version,
            choice,
            canonical_conflicts,
            kind=IdKind.REVIEW,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "a ballot records preference and does not establish factual truth"
        ),
        proposal=proposal,
        voter=activity.actor,
        choice=choice,
        rationale=rationale,
        conflicts=canonical_conflicts,
        eligible=not canonical_conflicts,
        activity=activity.id,
        method=activity.method,
    )


def decide(
    proposal: Proposal,
    votes: tuple[VoteRecord, ...],
    activity: GovernanceActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Decision:
    """Summarize deliberation and defer pending explicit manual ratification."""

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
        raise AdversarialInputError("one exact voter revision may vote only once")
    canonical_votes = tuple(
        sorted(
            votes,
            key=lambda vote: (
                str(vote.voter.id),
                vote.voter.version.major,
                vote.voter.version.minor,
                vote.voter.version.patch,
            ),
        )
    )
    _validate_decision_inputs(proposal, canonical_votes)
    _require_v1(proposal)
    refs = (
        proposal.provenance,
        proposal.policy.provenance,
        *(vote.provenance for vote in canonical_votes),
        *(vote.voter.provenance for vote in canonical_votes),
    )
    _prepare(
        activity=activity,
        action=GovernanceAction.DECIDE,
        subject=proposal.id,
        authority=authority,
        provenance=provenance,
        input_refs=refs,
        actors=(vote.voter for vote in canonical_votes),
    )
    signals = derive_governance_signals(proposal, canonical_votes)
    reasons = derive_decision_reasons(proposal.kind, signals)
    eligible = tuple(vote for vote in canonical_votes if vote.eligible)
    return Decision(
        id=_digest(
            "decision",
            activity.id,
            activity.version,
            proposal.id,
            proposal.version,
            tuple((vote.id, vote.version) for vote in canonical_votes),
            signals,
            kind=IdKind.DECISION,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "v1 has no ratified automatic aggregation or execution rule"
        ),
        proposal=proposal,
        decider=activity.actor,
        votes=canonical_votes,
        signals=signals,
        status=DecisionStatus.DEFERRED,
        reasons=reasons,
        support_count=sum(vote.choice is VoteChoice.SUPPORT for vote in eligible),
        oppose_count=sum(vote.choice is VoteChoice.OPPOSE for vote in eligible),
        abstain_count=sum(vote.choice is VoteChoice.ABSTAIN for vote in eligible),
        excluded_count=sum(not vote.eligible for vote in canonical_votes),
        activity=activity.id,
        method=activity.method,
    )


def route_appeal(
    decision: Decision,
    activity: GovernanceActivity,
    *,
    validation_appeal: Appeal | None = None,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> AppealRoute:
    """Route an appeal without resolving it or rewriting the prior decision."""

    if not isinstance(decision, Decision):
        raise MalformedInputError("decision must be a Decision")
    if validation_appeal is not None and not isinstance(validation_appeal, Appeal):
        raise MalformedInputError("validation_appeal must be an Appeal or None")
    destination, reason = _appeal_destination(decision, validation_appeal)
    _require_v1(decision)
    refs = [decision.provenance, decision.proposal.provenance]
    if validation_appeal is not None:
        refs.append(validation_appeal.provenance)
    _prepare(
        activity=activity,
        action=GovernanceAction.ROUTE_APPEAL,
        subject=decision.id,
        authority=authority,
        provenance=provenance,
        input_refs=refs,
    )
    return AppealRoute(
        id=_digest(
            "appeal-route",
            activity.id,
            activity.version,
            decision.id,
            decision.version,
            (
                (validation_appeal.id, validation_appeal.version)
                if validation_appeal is not None
                else None
            ),
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "routing preserves the dispute but does not determine its merits"
        ),
        decision=decision,
        appellant=activity.actor,
        validation_appeal=validation_appeal,
        destination=destination,
        status=RouteStatus.PENDING,
        reason=reason,
        activity=activity.id,
        method=activity.method,
    )


def _proposal_input_refs(
    policy: PolicyVersion,
    outcomes: tuple[Outcome, ...],
    estimates: tuple[ReliabilityEstimate, ...],
    economics_inputs: tuple[EconomicInput, ...],
) -> tuple[ProvenanceRef, ...]:
    refs = [policy.provenance]
    for outcome in outcomes:
        refs.extend(
            (
                outcome.provenance,
                outcome.submission.provenance,
                outcome.submission.candidate.provenance,
                outcome.submission.candidate.context.provenance,
            )
        )
    for estimate in estimates:
        refs.extend(
            (
                estimate.provenance,
                estimate.profile.provenance,
                estimate.subject.provenance,
            )
        )
    for item in economics_inputs:
        refs.append(item.provenance)
        if isinstance(item, RewardProposal):
            refs.extend((item.contribution.provenance, item.mechanism.provenance))
            if item.reputation is not None:
                refs.append(item.reputation.provenance)
        elif isinstance(item, SimulationResult):
            refs.append(item.mechanism.provenance)
        elif isinstance(item, ContributionEvent):
            refs.append(item.outcome.provenance)
    return tuple(dict.fromkeys(refs))
