"""Validation helpers for untrusted governance inputs."""

from __future__ import annotations

import unicodedata

from core import MalformedInputError, ResourceLimitError


def validate_text(value: str, *, owner: str, limit: int) -> None:
    if not isinstance(value, str) or not value.strip():
        raise MalformedInputError(f"{owner} must be non-empty text")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(unicodedata.category(char)[0] == "C" for char in value):
        raise MalformedInputError(f"{owner} must not contain control characters")


def validate_bounded_int(
    value: int,
    *,
    owner: str,
    minimum: int,
    maximum: int,
) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MalformedInputError(f"{owner} must be an int")
    if not minimum <= value <= maximum:
        raise ResourceLimitError(f"{owner} must be within [{minimum}, {maximum}]")
