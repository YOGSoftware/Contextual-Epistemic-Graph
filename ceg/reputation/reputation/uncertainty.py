"""Explicit uncertainty carried by reputation results."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from core import MalformedInputError, ResourceLimitError

__all__ = ["Uncertainty"]

MAX_REASON_LENGTH = 4_096


@dataclass(frozen=True)
class Uncertainty:
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise MalformedInputError("uncertainty reason must be non-empty text")
        if len(self.reason) > MAX_REASON_LENGTH:
            raise ResourceLimitError(
                f"uncertainty reason exceeds {MAX_REASON_LENGTH} characters"
            )
        if any(unicodedata.category(char)[0] == "C" for char in self.reason):
            raise MalformedInputError(
                "uncertainty reason must not contain control characters"
            )
