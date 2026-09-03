"""Small validation helpers for untrusted validation-workflow input."""

from __future__ import annotations

import unicodedata

from core import MalformedInputError, ResourceLimitError


def validate_text(value: object, *, owner: str, limit: int) -> str:
    """Return a bounded non-blank string without control/format characters."""

    if not isinstance(value, str):
        raise MalformedInputError(f"{owner} must be a str")
    if not value.strip():
        raise MalformedInputError(f"{owner} must be non-blank")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(
        unicodedata.category(char)[0] == "C"
        or unicodedata.category(char) in ("Zl", "Zp")
        for char in value
    ):
        raise MalformedInputError(f"{owner} contains control/format characters")
    return value
