"""Explicit uncertainty carried by validation records and abstentions."""

from __future__ import annotations

from dataclasses import dataclass

from ._validation import validate_text

__all__ = ["Uncertainty"]

MAX_REASON_LENGTH = 1_024


@dataclass(frozen=True)
class Uncertainty:
    reason: str

    def __post_init__(self) -> None:
        validate_text(
            self.reason,
            owner="Uncertainty.reason",
            limit=MAX_REASON_LENGTH,
        )

    def __str__(self) -> str:
        return f"uncertain: {self.reason}"
