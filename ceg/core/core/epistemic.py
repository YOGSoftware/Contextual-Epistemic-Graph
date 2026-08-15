"""Epistemic-state value types for the CEG core module.

An epistemic state is a versioned assessment of a target claim/entity that
carries its method, schema/method version, provenance reference, and time. The
state is one of: categorical (TRUE/FALSE/UNKNOWN), probabilistic (a calibrated
belief, never a truth claim), interval, argument-based (Dung-style
acceptability), or unresolved (abstention).

Invariants enforced here:
- every derived state identifies inputs (target), method, version, provenance, and time;
- "unknown is valid": UNRESOLVED is a first-class result, not an error;
- a probability is optional and is a belief, never equated with truth;
- missing provenance is a typed failure (MissingProvenanceError).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from .errors import MalformedInputError, MissingProvenanceError
from .ids import Id
from .provenance import ProvenanceRef
from .version import Version

__all__ = [
    "Acceptability",
    "ArgumentState",
    "CategoricalState",
    "EpistemicKind",
    "EpistemicState",
    "IntervalState",
    "ProbabilisticState",
    "TruthValue",
    "UnresolvedState",
]


def _now() -> datetime:
    return datetime.now(timezone.utc)


class EpistemicKind(Enum):
    """The kind of epistemic state a result carries."""

    CATEGORICAL = "categorical"
    PROBABILISTIC = "probabilistic"
    INTERVAL = "interval"
    ARGUMENT_BASED = "argument_based"
    UNRESOLVED = "unresolved"


class TruthValue(Enum):
    """A categorical truth assessment. UNKNOWN is a valid value: CEG abstains
    rather than guessing."""

    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class Acceptability(Enum):
    """Dung-style acceptability of an argument [DUNG-1995]."""

    ACCEPTABLE = "acceptable"
    REJECTED = "rejected"
    UNDECIDED = "undecided"


@dataclass(frozen=True)
class EpistemicState:
    """Base value type for an epistemic assessment.

    Concrete, usable states are the subclasses; this base carries the shared
    provenance/version/time envelope required by the CEG invariant that every
    derived state identifies inputs, method, version, and time.
    """

    target: Id
    method: str
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self._validate_shared()

    def _validate_shared(self) -> None:
        if not isinstance(self.target, Id):
            raise MalformedInputError(
                f"EpistemicState.target must be an Id, got {self.target!r}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"EpistemicState.method must be a non-empty str, got {self.method!r}"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"EpistemicState.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError(
                "EpistemicState requires a provenance reference"
            )
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"EpistemicState.provenance must be a ProvenanceRef, "
                f"got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"EpistemicState.timestamp must be a datetime, got {self.timestamp!r}"
            )

    @property
    def kind(self) -> EpistemicKind:
        raise NotImplementedError("EpistemicState is abstract; use a subclass")

    @property
    def inputs(self) -> Id:
        """The input/result target this state assesses."""
        return self.target


@dataclass(frozen=True, kw_only=True)
class CategoricalState(EpistemicState):
    value: TruthValue

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.value, TruthValue):
            raise MalformedInputError(
                f"CategoricalState.value must be a TruthValue, got {self.value!r}"
            )

    @property
    def kind(self) -> EpistemicKind:
        return EpistemicKind.CATEGORICAL


@dataclass(frozen=True, kw_only=True)
class ProbabilisticState(EpistemicState):
    probability: float

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.probability, float):
            raise MalformedInputError(
                f"ProbabilisticState.probability must be a float, got {self.probability!r}"
            )
        if not math.isfinite(self.probability):
            raise MalformedInputError("ProbabilisticState.probability must be finite")
        if not 0.0 <= self.probability <= 1.0:
            raise MalformedInputError(
                "ProbabilisticState.probability must be in [0, 1]"
            )

    @property
    def kind(self) -> EpistemicKind:
        return EpistemicKind.PROBABILISTIC


@dataclass(frozen=True, kw_only=True)
class IntervalState(EpistemicState):
    lower: float
    upper: float

    def __post_init__(self) -> None:
        super().__post_init__()
        for name, value in (("lower", self.lower), ("upper", self.upper)):
            if not isinstance(value, float) or not math.isfinite(value):
                raise MalformedInputError(
                    f"IntervalState.{name} must be a finite float, got {value!r}"
                )
        if not 0.0 <= self.lower <= self.upper <= 1.0:
            raise MalformedInputError(
                f"IntervalState must satisfy 0 <= lower <= upper <= 1, "
                f"got [{self.lower}, {self.upper}]"
            )

    @property
    def kind(self) -> EpistemicKind:
        return EpistemicKind.INTERVAL


@dataclass(frozen=True, kw_only=True)
class ArgumentState(EpistemicState):
    acceptability: Acceptability

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.acceptability, Acceptability):
            raise MalformedInputError(
                f"ArgumentState.acceptability must be an Acceptability, "
                f"got {self.acceptability!r}"
            )

    @property
    def kind(self) -> EpistemicKind:
        return EpistemicKind.ARGUMENT_BASED


@dataclass(frozen=True, kw_only=True)
class UnresolvedState(EpistemicState):
    reason: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isinstance(self.reason, str) or self.reason == "":
            raise MalformedInputError(
                f"UnresolvedState.reason must be a non-empty str, got {self.reason!r}"
            )

    @property
    def kind(self) -> EpistemicKind:
        return EpistemicKind.UNRESOLVED
