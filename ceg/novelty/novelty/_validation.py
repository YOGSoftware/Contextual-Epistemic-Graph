"""Private validation helpers for untrusted novelty text."""

from __future__ import annotations

import unicodedata

from core import MalformedInputError, ResourceLimitError


def validate_untrusted_text(value: object, *, owner: str, limit: int) -> str:
    """Validate one bounded, non-blank external text field."""

    if not isinstance(value, str) or not value.strip():
        raise MalformedInputError(f"{owner} must be a non-blank str")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} chars")
    if any(
        unicodedata.category(character)[0] == "C"
        or unicodedata.category(character) in ("Zl", "Zp")
        for character in value
    ):
        raise MalformedInputError(f"{owner} must not contain control characters")
    return value
