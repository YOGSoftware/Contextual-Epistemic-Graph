"""Versioned value types for the CEG core module.

Owns version numbers (:class:`Version`) and an auditable versioned wrapper
(:class:`Versioned`) that every module's results carry: a value, its version,
a provenance reference, and a timestamp. This implements the core contract's
"Outputs: auditable, versioned results consumed by all modules" and the
invariant that every derived state identifies inputs, method, version, and time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import total_ordering
from typing import Generic, TypeVar

from .errors import MalformedInputError, MissingProvenanceError
from .provenance import ProvenanceRef

T = TypeVar("T")

__all__ = ["Version", "Versioned"]


@total_ordering
@dataclass(frozen=True)
class Version:
    """A comparable, immutable semantic version.

    Ordering is by (major, minor, patch); prerelease tags are informational and
    do not participate in ordering (CEG does not define release-policy ordering).
    """

    major: int
    minor: int = 0
    patch: int = 0
    prerelease: str | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("major", self.major),
            ("minor", self.minor),
            ("patch", self.patch),
        ):
            # bool is a subclass of int and must be rejected as adversarial input.
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise MalformedInputError(
                    f"Version component '{name}' must be a non-negative int, got {value!r}"
                )
        if self.prerelease is not None and not isinstance(self.prerelease, str):
            raise MalformedInputError(
                f"Version prerelease must be str or None, got {self.prerelease!r}"
            )
        if self.prerelease == "":
            raise MalformedInputError("Version prerelease must not be empty")

    def _key(self) -> tuple[int, int, int]:
        return (self.major, self.minor, self.patch)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: Version) -> bool:
        return self._key() < other._key()

    def __hash__(self) -> int:
        return hash(self._key())

    def __str__(self) -> str:
        base = f"{self.major}.{self.minor}.{self.patch}"
        return f"{base}-{self.prerelease}" if self.prerelease else base


def _now() -> datetime:
    # Deterministic for tests: UTC timestamps.
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Versioned(Generic[T]):
    """An auditable, versioned result.

    Wraps a value with the version that produced it, a provenance reference,
    and the time it was produced. Both version and provenance are required:
    a versioned result without provenance is incomplete (MissingProvenanceError).
    """

    value: T
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if self.version is None:
            raise MalformedInputError("Versioned requires a version")
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"Versioned.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError("Versioned requires a provenance reference")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"Versioned.provenance must be a ProvenanceRef, got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"Versioned.timestamp must be a datetime, got {self.timestamp!r}"
            )
