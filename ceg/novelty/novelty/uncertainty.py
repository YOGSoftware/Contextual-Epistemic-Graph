"""Uncertainty carried by novelty records and results.

The novelty contract requires every immutable record and assessment result to
carry provenance, method/schema version, and uncertainty. :class:`Uncertainty`
is a small, optional value: an explicit reason a result is not fully settled.
Absence (``None``) means no stated uncertainty; it is not a claim of certainty.
Abstention itself (e.g. an ``ABSTAIN`` classification) is represented by the
classification label, not by this note.
"""

from __future__ import annotations

from dataclasses import dataclass

from ._validation import validate_untrusted_text

__all__ = ["Uncertainty"]

MAX_REASON_LENGTH = 1_024


@dataclass(frozen=True)
class Uncertainty:
    """An explicit statement that a record or result carries uncertainty.

    ``reason`` is a non-empty description of what is unresolved. External text
    is treated as untrusted, so the reason is validated (non-empty str) and
    length-bounded.
    """

    reason: str

    def __post_init__(self) -> None:
        validate_untrusted_text(
            self.reason,
            owner="Uncertainty.reason",
            limit=MAX_REASON_LENGTH,
        )

    def __str__(self) -> str:
        return f"uncertain: {self.reason}"
