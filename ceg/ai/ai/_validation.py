"""Bounded validation helpers for untrusted AI boundary values."""

from __future__ import annotations

import unicodedata
from datetime import datetime, timedelta

from core import MalformedInputError, ResourceLimitError

SHA256_HEX_LENGTH = 64
_HEX = frozenset("0123456789abcdef")


def validate_text(value: object, *, owner: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise MalformedInputError(f"{owner} must be non-empty text")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(unicodedata.category(char)[0] == "C" for char in value):
        raise MalformedInputError(f"{owner} must not contain control characters")
    return value


def validate_digest(value: object, *, owner: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != SHA256_HEX_LENGTH
        or any(char not in _HEX for char in value)
    ):
        raise MalformedInputError(f"{owner} must be a lowercase SHA-256 digest")
    return value


def validate_utc(value: object, *, owner: str) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise MalformedInputError(f"{owner} must be timezone-aware UTC")
    return value
