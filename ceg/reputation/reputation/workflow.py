"""Authorized derivation of reputation events, profiles, and abstentions."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable

from core import (
    AdversarialInputError,
    AmbiguityError,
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
from validation import Outcome, Review

from .domain import (
    MAX_EVENTS,
    DecayPolicy,
    DomainProfile,
    EstimateReason,
    EstimateStatus,
    EventSignal,
    EvidenceBasis,
    ReliabilityEstimate,
    ReputationAction,
    ReputationActivity,
    ReputationEvent,
    _outcome_domain_terms,
    derive_appeal_state,
    derive_signal,
)
from .errors import AuthorizationError
from .ports import AuthorizationPort, ProvenanceResolver
from .uncertainty import Uncertainty

__all__ = ["build_profile", "estimate_reliability", "record_event"]


def _digest(prefix: str, *parts: object, kind: IdKind) -> Id:
    digest = hashlib.sha256(repr(parts).encode("utf-8")).hexdigest()
    return Id(kind, f"reputation-{prefix}:{digest}")


def _require_activity(activity: ReputationActivity, action: ReputationAction) -> None:
    if not isinstance(activity, ReputationActivity):
        raise MalformedInputError("activity must be a ReputationActivity")
    if activity.action is not action:
        raise MalformedInputError(
            f"{action.value} requires a matching reputation activity"
        )


def _authorize(
    authority: AuthorizationPort,
    activity: ReputationActivity,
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
            raise MissingProvenanceError("reputation input has malformed provenance")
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
    activity: ReputationActivity,
    action: ReputationAction,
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
            "reputation activity provenance must be distinct from every input"
        )
    _resolve_agent(resolver, activity.actor)
    _resolve_agent(resolver, subject)


def _validate_domain(domain: Id, domain_version: Version) -> None:
    if not isinstance(domain, Id):
        raise MalformedInputError("domain must be an Id")
    if domain.kind is IdKind.ONTOLOGY_CLASS:
        raise UnsupportedSemanticsError(
            "v1 reputation domains require a context-versioned ontology term"
        )
    if domain.kind is not IdKind.ONTOLOGY_TERM:
        raise MalformedInputError("domain must be a canonical ontology term identity")
    if not isinstance(domain_version, Version):
        raise MalformedInputError("domain_version must be a Version")


def record_event(
    outcome: Outcome,
    review: Review,
    domain: Id,
    domain_version: Version,
    activity: ReputationActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> ReputationEvent:
    """Record one exact review/outcome relation as procedural evidence only."""

    if not isinstance(outcome, Outcome):
        raise MalformedInputError("outcome must be a validation Outcome")
    if not isinstance(review, Review):
        raise MalformedInputError("review must be a validation Review")
    _validate_domain(domain, domain_version)
    if review not in outcome.reviews:
        raise AmbiguityError("review is not an exact member of the supplied outcome")
    if domain not in review.expertise:
        raise AmbiguityError("review does not declare the supplied reputation domain")
    domain_terms = tuple(
        term
        for term in _outcome_domain_terms(outcome)
        if term.id == domain and term.version == domain_version
    )
    if not domain_terms:
        raise AmbiguityError(
            "domain revision is not represented in the reviewed candidate context"
        )
    _prepare(
        activity=activity,
        action=ReputationAction.RECORD_EVENT,
        subject=review.reviewer,
        authority=authority,
        resolver=provenance,
        input_refs=(
            outcome.provenance,
            review.provenance,
            outcome.submission.candidate.context.provenance,
            *(term.provenance for term in domain_terms),
        ),
    )
    signal = derive_signal(review, outcome)
    return ReputationEvent(
        id=_digest(
            "event",
            activity.id,
            activity.version,
            outcome.id,
            outcome.version,
            review.id,
            review.version,
            domain,
            domain_version,
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "validation outcome is procedural evidence, not independently resolved "
            "truth or predictive accuracy"
        ),
        subject=review.reviewer,
        domain=domain,
        domain_version=domain_version,
        outcome=outcome,
        review=review,
        signal=signal,
        basis=EvidenceBasis.PROCEDURAL_OUTCOME,
        appeal_state=derive_appeal_state(outcome),
        activity=activity.id,
        method=activity.method,
    )


def build_profile(
    subject: AgentRef,
    domain: Id,
    domain_version: Version,
    events: tuple[ReputationEvent, ...],
    activity: ReputationActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> DomainProfile:
    """Build a reproducible domain-local profile from complete exact events."""

    if not isinstance(subject, AgentRef):
        raise MalformedInputError("subject must be an AgentRef")
    _validate_domain(domain, domain_version)
    if not isinstance(events, tuple) or not all(
        isinstance(item, ReputationEvent) for item in events
    ):
        raise MalformedInputError("events must contain ReputationEvent values")
    if len(events) > MAX_EVENTS:
        raise ResourceLimitError(f"profile exceeds {MAX_EVENTS} events")
    if len({item.id for item in events}) != len(events):
        raise AdversarialInputError(
            "multiple revisions or replays of one event cannot be double-counted"
        )
    if any(
        item.subject != subject
        or item.domain != domain
        or item.domain_version != domain_version
        for item in events
    ):
        raise AmbiguityError(
            "events cannot cross subject, domain, or domain-version boundaries"
        )
    _prepare(
        activity=activity,
        action=ReputationAction.BUILD_PROFILE,
        subject=subject,
        authority=authority,
        resolver=provenance,
        input_refs=tuple(item.provenance for item in events),
    )
    ordered = tuple(sorted(events, key=lambda item: (item.timestamp, item.id.value)))
    return DomainProfile(
        id=_digest(
            "profile",
            activity.id,
            activity.version,
            subject.id,
            subject.version,
            domain,
            domain_version,
            tuple((item.id, item.version) for item in ordered),
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "profile summarizes procedural history only; no decay, transfer, or "
            "predictive-reliability inference is applied"
        ),
        subject=subject,
        domain=domain,
        domain_version=domain_version,
        events=ordered,
        aligned_count=sum(
            item.signal is EventSignal.PROCEDURALLY_ALIGNED for item in ordered
        ),
        abstention_count=sum(
            item.signal is EventSignal.JUSTIFIED_ABSTENTION for item in ordered
        ),
        unresolved_count=sum(item.signal is EventSignal.UNRESOLVED for item in ordered),
        observation_start=ordered[0].timestamp if ordered else None,
        observation_end=ordered[-1].timestamp if ordered else None,
        decay=DecayPolicy.NONE,
        activity=activity.id,
        method=activity.method,
    )


def estimate_reliability(
    profile: DomainProfile,
    activity: ReputationActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> ReliabilityEstimate:
    """Abstain rather than infer predictive quality from procedural consensus."""

    if not isinstance(profile, DomainProfile):
        raise MalformedInputError("profile must be a DomainProfile")
    _prepare(
        activity=activity,
        action=ReputationAction.ESTIMATE,
        subject=profile.subject,
        authority=authority,
        resolver=provenance,
        input_refs=(profile.provenance,),
    )
    reason = (
        EstimateReason.NO_EVENTS
        if not profile.events
        else EstimateReason.NO_INDEPENDENT_RESOLUTION
    )
    return ReliabilityEstimate(
        id=_digest(
            "estimate",
            activity.id,
            activity.version,
            profile.id,
            profile.version,
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=Uncertainty(
            "predictive reliability is unknown because validation provides "
            "procedural outcomes, not independently resolved truth"
        ),
        profile=profile,
        subject=profile.subject,
        domain=profile.domain,
        domain_version=profile.domain_version,
        status=EstimateStatus.ABSTAIN,
        reason=reason,
        value=None,
        interval_low=None,
        interval_high=None,
        informative_events=0,
        total_events=len(profile.events),
        activity=activity.id,
        method=activity.method,
    )
