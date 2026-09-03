"""Validation helpers for untrusted API boundary values."""

from __future__ import annotations

import math
import unicodedata
from datetime import datetime, timedelta

from core import MalformedInputError, ResourceLimitError

MAX_TEXT_LENGTH = 32_768
MAX_COLLECTION_ITEMS = 1_024
MAX_JSON_DEPTH = 16


def validate_text(
    value: object,
    *,
    owner: str,
    limit: int = MAX_TEXT_LENGTH,
    allow_empty: bool = False,
) -> str:
    if not isinstance(value, str):
        raise MalformedInputError(f"{owner} must be text")
    if not allow_empty and not value.strip():
        raise MalformedInputError(f"{owner} must be non-blank text")
    if len(value) > limit:
        raise ResourceLimitError(f"{owner} exceeds {limit} characters")
    if any(unicodedata.category(char)[0] == "C" for char in value):
        raise MalformedInputError(f"{owner} must not contain control characters")
    return value


def validate_utc(value: object, *, owner: str) -> datetime:
    if not isinstance(value, datetime) or value.utcoffset() != timedelta(0):
        raise MalformedInputError(f"{owner} must be timezone-aware UTC")
    return value


def validate_finite_number(value: float, *, owner: str) -> None:
    if not math.isfinite(value):
        raise MalformedInputError(f"{owner} must be finite")
