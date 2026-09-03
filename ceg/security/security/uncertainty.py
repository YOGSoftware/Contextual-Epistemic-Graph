"""Explicit uncertainty for security records and abstaining findings."""

from __future__ import annotations

from dataclasses import dataclass

from ._validation import validate_text

__all__ = ["Uncertainty"]


@dataclass(frozen=True)
class Uncertainty:
    reason: str

    def __post_init__(self) -> None:
        validate_text(self.reason, owner="Uncertainty.reason", limit=4_096)
