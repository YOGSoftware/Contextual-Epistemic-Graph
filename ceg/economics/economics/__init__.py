"""CEG simulation-first economics boundary.

The bounded v1 contract records exact validated contributions and evaluates an
explicit no-transfer control. It never changes epistemic state, infers truth or
social value, executes payment, or turns reputation into wealth.
"""

from .domain import (
    ContributionEvent,
    ContributionKind,
    EconomicsAction,
    EconomicsActivity,
    MechanismKind,
    MechanismSpec,
    RewardProposal,
    RewardReason,
    RewardStatus,
    SimulationResult,
    derive_reward_reasons,
)
from .errors import AuthorizationError
from .object import EconomicsObject
from .ports import AuthorizationPort, EconomicsRepository, ProvenanceResolver
from .reference import InMemoryEconomicsRepository
from .uncertainty import Uncertainty
from .workflow import (
    define_no_transfer_mechanism,
    propose_reward,
    record_contribution,
    simulate,
)

__all__ = [
    "AuthorizationError",
    "AuthorizationPort",
    "ContributionEvent",
    "ContributionKind",
    "EconomicsAction",
    "EconomicsActivity",
    "EconomicsObject",
    "EconomicsRepository",
    "InMemoryEconomicsRepository",
    "MechanismKind",
    "MechanismSpec",
    "ProvenanceResolver",
    "RewardProposal",
    "RewardReason",
    "RewardStatus",
    "SimulationResult",
    "Uncertainty",
    "define_no_transfer_mechanism",
    "derive_reward_reasons",
    "propose_reward",
    "record_contribution",
    "simulate",
]
