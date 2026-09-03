"""Validation helpers for untrusted security-boundary data."""

from __future__ import annotations

import unicodedata
from datetime import datetime, timedelta

from core import Id, IdKind, MalformedInputError, ResourceLimitError

MAX_COLLECTION_ITEMS = 1_024
MAX_TEXT_LENGTH = 8_192


def validate_text(
    value: object,
    *,
    owner: str,
    limit: int = MAX_TEXT_LENGTH,
) -> str:
    if not isinstance(value, str) or not value.strip():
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


def require_namespaced_id(
    value: object,
    *,
    owner: str,
    kind: IdKind,
    prefix: str,
) -> Id:
    if not isinstance(value, Id) or value.kind is not kind:
        raise MalformedInputError(f"{owner} must use {kind.value} identity")
    if not value.value.startswith(prefix):
        raise MalformedInputError(f"{owner} must use the {prefix!r} namespace")
    return value


def validate_tuple(
    values: object,
    *,
    owner: str,
    item_type: type[object],
) -> tuple[object, ...]:
    if not isinstance(values, tuple) or not all(
        isinstance(value, item_type) for value in values
    ):
        raise MalformedInputError(
            f"{owner} must be a tuple of {item_type.__name__} values"
        )
    if len(values) > MAX_COLLECTION_ITEMS:
        raise ResourceLimitError(f"{owner} exceeds {MAX_COLLECTION_ITEMS} items")
    return values
