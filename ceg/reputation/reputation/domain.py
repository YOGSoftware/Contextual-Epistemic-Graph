"""Immutable domain records for conservative reputation histories.

The v1 boundary records exact validation procedure without treating it as
ground truth.  A numerical predictive-reliability estimate therefore abstains
until an independently resolved, versioned outcome is available.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)
from provenance import AgentRef
from validation import Outcome, OutcomeStatus, Review, ReviewVerdict

from ._validation import validate_text
from .object import ReputationObject

__all__ = [
    "AppealState",
    "DecayPolicy",
    "DomainProfile",
    "EstimateReason",
    "EstimateStatus",
    "EventSignal",
    "EvidenceBasis",
    "ReliabilityEstimate",
    "ReputationAction",
    "ReputationActivity",
    "ReputationEvent",
]

MAX_EVENTS = 10_000
MAX_METHOD_LENGTH = 256


class ReputationAction(Enum):
    RECORD_EVENT = "record_event"
    BUILD_PROFILE = "build_profile"
    ESTIMATE = "estimate"


class EvidenceBasis(Enum):
    """What an event can establish; v1 deliberately has no truth basis."""

    PROCEDURAL_OUTCOME = "procedural_outcome"


class EventSignal(Enum):
    PROCEDURALLY_ALIGNED = "procedurally_aligned"
    JUSTIFIED_ABSTENTION = "justified_abstention"
    UNRESOLVED = "unresolved"


class AppealState(Enum):
    """Visible state of the exact supplied outcome, not a claim of finality."""

    NO_REEVALUATION_RECORDED = "no_reevaluation_recorded"
    REEVALUATED = "reevaluated"


class DecayPolicy(Enum):
    NONE = "none"


class EstimateStatus(Enum):
    ABSTAIN = "abstain"


class EstimateReason(Enum):
    NO_EVENTS = "no_events"
    NO_INDEPENDENT_RESOLUTION = "no_independent_resolution"


@dataclass(frozen=True, kw_only=True)
class ReputationActivity(ReputationObject):
    action: ReputationAction
    method: str
    actor: AgentRef

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("ReputationActivity.id must be ACTIVITY-kind")
        if not isinstance(self.action, ReputationAction):
            raise MalformedInputError(
                "ReputationActivity.action must be a ReputationAction"
            )
        validate_text(
            self.method,
            owner="ReputationActivity.method",
            limit=MAX_METHOD_LENGTH,
        )
        if not isinstance(self.actor, AgentRef):
            raise MalformedInputError("ReputationActivity.actor must be an AgentRef")
        if self.provenance == self.actor.provenance:
            raise MalformedInputError(
                "reputation activity provenance must be distinct from actor provenance"
            )


def derive_signal(review: Review, outcome: Outcome) -> EventSignal:
    if review.verdict is ReviewVerdict.ABSTAIN:
        return EventSignal.JUSTIFIED_ABSTENTION
    if outcome.status in (
        OutcomeStatus.PROCEDURALLY_SUPPORTED,
        OutcomeStatus.PROCEDURALLY_REJECTED,
    ):
        return EventSignal.PROCEDURALLY_ALIGNED
    return EventSignal.UNRESOLVED


def derive_appeal_state(outcome: Outcome) -> AppealState:
    if outcome.prior_outcome is not None and outcome.appeal is not None:
        return AppealState.REEVALUATED
    return AppealState.NO_REEVALUATION_RECORDED


def _outcome_domain_terms(outcome: Outcome) -> tuple[Any, ...]:
    """Return exact vocabulary records that scope the reviewed candidate."""

    return tuple(
        dimension.definition.term
        for dimension in outcome.submission.candidate.context.dimensions
        if dimension.definition is not None
    )


@dataclass(frozen=True, kw_only=True)
class ReputationEvent(ReputationObject):
    subject: AgentRef
    domain: Id
    domain_version: Version
    outcome: Outcome = field(repr=False)
    review: Review = field(repr=False)
    signal: EventSignal
    basis: EvidenceBasis
    appeal_state: AppealState
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("ReputationEvent.id must be RESULT-kind")
        if not isinstance(self.subject, AgentRef):
            raise MalformedInputError("ReputationEvent.subject must be an AgentRef")
        if not isinstance(self.domain, Id):
            raise MalformedInputError("ReputationEvent.domain must be an Id")
        if self.domain.kind is IdKind.ONTOLOGY_CLASS:
            raise UnsupportedSemanticsError(
                "v1 reputation domains require a context-versioned ontology term"
            )
        if self.domain.kind is not IdKind.ONTOLOGY_TERM:
            raise MalformedInputError(
                "ReputationEvent.domain must be a canonical ontology term Id"
            )
        if not isinstance(self.domain_version, Version):
            raise MalformedInputError(
                "ReputationEvent.domain_version must be a Version"
            )
        if not isinstance(self.outcome, Outcome):
            raise MalformedInputError("ReputationEvent.outcome must be an Outcome")
        if not isinstance(self.review, Review):
            raise MalformedInputError("ReputationEvent.review must be a Review")
        if self.review not in self.outcome.reviews:
            raise MalformedInputError(
                "ReputationEvent review must be an exact member of the outcome"
            )
        if self.subject != self.review.reviewer:
            raise MalformedInputError(
                "ReputationEvent subject must be the exact reviewer revision"
            )
        if self.domain not in self.review.expertise:
            raise MalformedInputError(
                "ReputationEvent domain must be declared in review expertise"
            )
        if not any(
            term.id == self.domain and term.version == self.domain_version
            for term in _outcome_domain_terms(self.outcome)
        ):
            raise MalformedInputError(
                "ReputationEvent domain revision must be present in candidate context"
            )
        if self.signal is not derive_signal(self.review, self.outcome):
            raise MalformedInputError(
                "ReputationEvent signal must be derived from review/outcome procedure"
            )
        if self.basis is not EvidenceBasis.PROCEDURAL_OUTCOME:
            raise MalformedInputError("v1 supports only procedural outcome evidence")
        if self.appeal_state is not derive_appeal_state(self.outcome):
            raise MalformedInputError(
                "ReputationEvent appeal state must match the exact outcome"
            )
        _validate_activity_envelope(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError(
                "procedural reputation events require an uncertainty label"
            )


def _event_key(event: ReputationEvent) -> tuple[datetime, str, Version]:
    return event.timestamp, event.id.value, event.version


@dataclass(frozen=True, kw_only=True)
class DomainProfile(ReputationObject):
    subject: AgentRef
    domain: Id
    domain_version: Version
    events: tuple[ReputationEvent, ...]
    aligned_count: int
    abstention_count: int
    unresolved_count: int
    observation_start: datetime | None
    observation_end: datetime | None
    decay: DecayPolicy
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("DomainProfile.id must be RESULT-kind")
        if not isinstance(self.subject, AgentRef):
            raise MalformedInputError("DomainProfile.subject must be an AgentRef")
        if not isinstance(self.domain, Id):
            raise MalformedInputError("DomainProfile.domain must be an Id")
        if self.domain.kind is IdKind.ONTOLOGY_CLASS:
            raise UnsupportedSemanticsError(
                "v1 reputation domains require a context-versioned ontology term"
            )
        if self.domain.kind is not IdKind.ONTOLOGY_TERM:
            raise MalformedInputError(
                "DomainProfile.domain must be a canonical ontology term Id"
            )
        if not isinstance(self.domain_version, Version):
            raise MalformedInputError("DomainProfile.domain_version must be a Version")
        if not isinstance(self.events, tuple) or not all(
            isinstance(item, ReputationEvent) for item in self.events
        ):
            raise MalformedInputError(
                "DomainProfile.events must contain ReputationEvent values"
            )
        if len(self.events) > MAX_EVENTS:
            raise ResourceLimitError(f"DomainProfile exceeds {MAX_EVENTS} events")
        if len({item.id for item in self.events}) != len(self.events):
            raise MalformedInputError(
                "DomainProfile events must use unique stable identities"
            )
        if tuple(sorted(self.events, key=_event_key)) != self.events:
            raise MalformedInputError(
                "DomainProfile events must be deterministically ordered"
            )
        if any(
            item.subject != self.subject
            or item.domain != self.domain
            or item.domain_version != self.domain_version
            for item in self.events
        ):
            raise MalformedInputError(
                "DomainProfile events must match the exact subject/domain revision"
            )
        expected_counts = (
            sum(
                item.signal is EventSignal.PROCEDURALLY_ALIGNED for item in self.events
            ),
            sum(
                item.signal is EventSignal.JUSTIFIED_ABSTENTION for item in self.events
            ),
            sum(item.signal is EventSignal.UNRESOLVED for item in self.events),
        )
        if (
            self.aligned_count,
            self.abstention_count,
            self.unresolved_count,
        ) != expected_counts:
            raise MalformedInputError(
                "DomainProfile counts must be derived from its complete event history"
            )
        expected_window = (
            (self.events[0].timestamp, self.events[-1].timestamp)
            if self.events
            else (None, None)
        )
        if (self.observation_start, self.observation_end) != expected_window:
            raise MalformedInputError(
                "DomainProfile observation window must cover its ordered events"
            )
        if self.decay is not DecayPolicy.NONE:
            raise MalformedInputError("v1 supports only explicit no-decay profiles")
        _validate_activity_envelope(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError(
                "procedural-only domain profiles require uncertainty"
            )


@dataclass(frozen=True, kw_only=True)
class ReliabilityEstimate(ReputationObject):
    profile: DomainProfile
    subject: AgentRef
    domain: Id
    domain_version: Version
    status: EstimateStatus
    reason: EstimateReason
    value: float | None
    interval_low: float | None
    interval_high: float | None
    informative_events: int
    total_events: int
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("ReliabilityEstimate.id must be RESULT-kind")
        if not isinstance(self.profile, DomainProfile):
            raise MalformedInputError(
                "ReliabilityEstimate.profile must be a DomainProfile"
            )
        if (
            self.subject != self.profile.subject
            or self.domain != self.profile.domain
            or self.domain_version != self.profile.domain_version
        ):
            raise MalformedInputError(
                "ReliabilityEstimate must preserve the exact profile scope"
            )
        expected_reason = (
            EstimateReason.NO_EVENTS
            if not self.profile.events
            else EstimateReason.NO_INDEPENDENT_RESOLUTION
        )
        if (
            self.status is not EstimateStatus.ABSTAIN
            or self.reason is not expected_reason
        ):
            raise MalformedInputError(
                "v1 reliability estimates must conservatively abstain"
            )
        if any(
            value is not None
            for value in (self.value, self.interval_low, self.interval_high)
        ):
            raise MalformedInputError(
                "abstaining reliability estimates cannot contain numeric values"
            )
        if self.informative_events != 0:
            raise MalformedInputError(
                "procedural outcomes are not independently informative truth events"
            )
        if self.total_events != len(self.profile.events):
            raise MalformedInputError(
                "ReliabilityEstimate.total_events must preserve profile event count"
            )
        _validate_activity_envelope(self.activity, self.method)
        if self.uncertainty is None:
            raise MalformedInputError("abstaining estimates require uncertainty")


def _validate_activity_envelope(activity: Id, method: str) -> None:
    if not isinstance(activity, Id) or activity.kind is not IdKind.ACTIVITY:
        raise MalformedInputError("reputation result activity must be ACTIVITY-kind")
    validate_text(method, owner="reputation result method", limit=MAX_METHOD_LENGTH)
