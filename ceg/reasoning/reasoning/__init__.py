"""Composition of symbolic, probabilistic, and argumentation results."""

from .compose import compose, record_method_result
from .domain import (
    CompositeAssessment,
    CompositeStatus,
    MethodKind,
    MethodResult,
    ReasoningActivity,
    ReasoningRequest,
)

__all__ = [
    "CompositeAssessment",
    "CompositeStatus",
    "MethodKind",
    "MethodResult",
    "ReasoningActivity",
    "ReasoningRequest",
    "compose",
    "record_method_result",
]
