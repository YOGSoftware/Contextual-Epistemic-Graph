"""CEG domain-specific, provenance-preserving reputation histories.

The bounded v1 contract records procedural validation history and explicitly
abstains from predictive-reliability scoring without independent resolution.
"""

from .domain import (
    AppealState,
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
)
from .errors import AuthorizationError
from .object import ReputationObject
from .ports import AuthorizationPort, ProvenanceResolver, ReputationRepository
from .reference import InMemoryReputationRepository
from .uncertainty import Uncertainty
from .workflow import build_profile, estimate_reliability, record_event

__all__ = [
    "AppealState",
    "AuthorizationError",
    "AuthorizationPort",
    "DecayPolicy",
    "DomainProfile",
    "EstimateReason",
    "EstimateStatus",
    "EventSignal",
    "EvidenceBasis",
    "InMemoryReputationRepository",
    "ProvenanceResolver",
    "ReliabilityEstimate",
    "ReputationAction",
    "ReputationActivity",
    "ReputationEvent",
    "ReputationObject",
    "ReputationRepository",
    "Uncertainty",
    "build_profile",
    "estimate_reliability",
    "record_event",
]
