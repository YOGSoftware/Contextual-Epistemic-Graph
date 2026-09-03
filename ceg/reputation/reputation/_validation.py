"""Bounded untrusted-text validation."""

import unicodedata

from core import MalformedInputError, ResourceLimitError


def validate_text(value: object, *, owner: str, limit: int) -> None:
    if not isinstance(value, str) or not value.strip():
        raise MalformedInputError(f"{owner} must be non-empty text")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(unicodedata.category(char)[0] == "C" for char in value):
        raise MalformedInputError(f"{owner} must not contain control characters")
