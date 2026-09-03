"""CEG conservative, auditable governance boundary.

Governance records proposals, ballots, decisions, policy, and appeal routes.
The v1 baseline requires manual ratification and performs no truth vote,
automatic protocol mutation, or treasury transfer.
"""

from .domain import (
    AppealDestination,
    AppealRoute,
    Decision,
    DecisionReason,
    DecisionStatus,
    GovernanceAction,
    GovernanceActivity,
    GovernanceConflict,
    GovernanceSignal,
    PolicyRule,
    PolicyStatus,
    PolicyVersion,
    Proposal,
    ProposalKind,
    RouteReason,
    RouteStatus,
    VoteChoice,
    VoteRecord,
    derive_decision_reasons,
    derive_governance_signals,
)
from .errors import AuthorizationError
from .object import GovernanceObject
from .ports import AuthorizationPort, GovernanceRepository, ProvenanceResolver
from .reference import InMemoryGovernanceRepository
from .uncertainty import Uncertainty
from .workflow import (
    decide,
    publish_policy,
    record_vote,
    route_appeal,
    submit_proposal,
)

__all__ = [
    "AppealDestination",
    "AppealRoute",
    "AuthorizationError",
    "AuthorizationPort",
    "Decision",
    "DecisionReason",
    "DecisionStatus",
    "GovernanceAction",
    "GovernanceActivity",
    "GovernanceConflict",
    "GovernanceObject",
    "GovernanceRepository",
    "GovernanceSignal",
    "InMemoryGovernanceRepository",
    "PolicyRule",
    "PolicyStatus",
    "PolicyVersion",
    "Proposal",
    "ProposalKind",
    "ProvenanceResolver",
    "RouteReason",
    "RouteStatus",
    "Uncertainty",
    "VoteChoice",
    "VoteRecord",
    "decide",
    "derive_decision_reasons",
    "derive_governance_signals",
    "publish_policy",
    "record_vote",
    "route_appeal",
    "submit_proposal",
]
