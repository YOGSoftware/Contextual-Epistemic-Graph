"""Small validation helpers for untrusted economics inputs."""

from __future__ import annotations

import unicodedata

from core import MalformedInputError, ResourceLimitError

MAX_SEED = (1 << 63) - 1


def validate_seed(value: int, *, owner: str = "seed") -> None:
    """Require a deterministic seed that is safe to serialize and hash."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise MalformedInputError(f"{owner} must be an int")
    if not 0 <= value <= MAX_SEED:
        raise ResourceLimitError(f"{owner} must be within [0, {MAX_SEED}]")


def validate_text(value: str, *, owner: str, limit: int) -> None:
    if not isinstance(value, str) or not value.strip():
        raise MalformedInputError(f"{owner} must be non-empty text")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(unicodedata.category(char)[0] == "C" for char in value):
        raise MalformedInputError(f"{owner} must not contain control characters")
