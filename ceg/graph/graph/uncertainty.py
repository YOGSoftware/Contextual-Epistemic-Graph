"""Uncertainty carried by graph records and results.

The graph contract requires every immutable result to carry provenance,
method/schema version, and uncertainty. :class:`Uncertainty` is a small,
optional value: an explicit reason a result is not fully settled. Absence
(``None``) means no stated uncertainty; it is not a claim of certainty.
Abstention itself is represented by dedicated outcomes (e.g. an empty traversal
result) rather than by this note.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import MalformedInputError, ResourceLimitError

__all__ = ["Uncertainty"]

MAX_REASON_LENGTH = 1_024


@dataclass(frozen=True)
class Uncertainty:
    """An explicit statement that a result carries uncertainty.

    ``reason`` is a non-empty description of what is unresolved. External text
    is treated as untrusted, so the reason is validated (non-empty str) and
    length-bounded.
    """

    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.reason, str):
            raise MalformedInputError(
                f"Uncertainty.reason must be a str, got {self.reason!r}"
            )
        if self.reason == "":
            raise MalformedInputError("Uncertainty.reason must not be empty")
        if len(self.reason) > MAX_REASON_LENGTH:
            raise ResourceLimitError(
                f"Uncertainty.reason exceeds {MAX_REASON_LENGTH} chars"
            )

    def __str__(self) -> str:
        return f"uncertain: {self.reason}"
