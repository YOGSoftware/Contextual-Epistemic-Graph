"""CEG models module.

Owns immutable, auditable models, theories, assumptions, predictions, validity
domains, declared approximation assessment, and the abstract model-store port.
It consumes only canonical ``core``, ``ontology``, and ``context`` contracts.
"""

from .approximation import (
    ApproximationActivity,
    ApproximationRelation,
    ApproximationResult,
    assess_approximation,
)
from .assumption import Assumption
from .model import Approximation, Model, ModelStatus
from .object import ModelObject
from .ports import ModelStore
from .prediction import Prediction
from .reference import InMemoryModelStore
from .theory import Theory
from .uncertainty import Uncertainty
from .validity_domain import ValidityDomain

__all__ = [
    "Approximation",
    "ApproximationActivity",
    "ApproximationRelation",
    "ApproximationResult",
    "Assumption",
    "InMemoryModelStore",
    "Model",
    "ModelObject",
    "ModelStatus",
    "ModelStore",
    "Prediction",
    "Theory",
    "Uncertainty",
    "ValidityDomain",
    "assess_approximation",
]
