"""Authenticated opaque cursor contract with exact revision pinning."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
from dataclasses import dataclass
from enum import Enum

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)

from ._validation import validate_text
from .dto import ResourceRevision

__all__ = ["Cursor", "CursorCodec", "SortDirection"]

MAX_CURSOR_TOKEN = 4_096
_BASE64URL = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
)


class SortDirection(Enum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


@dataclass(frozen=True)
class Cursor:
    schema_version: Version
    collection: str
    sort_key: str
    direction: SortDirection
    last: ResourceRevision

    def __post_init__(self) -> None:
        if not isinstance(self.schema_version, Version):
            raise MalformedInputError("Cursor.schema_version must be a Version")
        validate_text(self.collection, owner="Cursor.collection", limit=256)
        validate_text(self.sort_key, owner="Cursor.sort_key", limit=256)
        if not isinstance(self.direction, SortDirection):
            raise MalformedInputError("Cursor.direction must be a SortDirection")
        if not isinstance(self.last, ResourceRevision):
            raise MalformedInputError("Cursor.last must be a ResourceRevision")


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    if not value or any(char not in _BASE64URL for char in value):
        raise MalformedInputError("cursor token is not valid base64url")
    padding = "=" * (-len(value) % 4)
    try:
        return base64.b64decode(value + padding, altchars=b"-_", validate=True)
    except (binascii.Error, ValueError, UnicodeEncodeError) as exc:
        raise MalformedInputError("cursor token is not valid base64url") from exc


def _version_payload(version: Version) -> list[object]:
    return [version.major, version.minor, version.patch, version.prerelease]


def _parse_version(value: object) -> Version:
    if not isinstance(value, list) or len(value) != 4:
        raise MalformedInputError("cursor version payload is malformed")
    return Version(value[0], value[1], value[2], value[3])


class CursorCodec:
    def __init__(
        self,
        secret: bytes,
        *,
        supported_schema_versions: tuple[Version, ...],
    ) -> None:
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise MalformedInputError("cursor secret must contain at least 32 bytes")
        if len(secret) > 4_096:
            raise ResourceLimitError("cursor secret exceeds 4096 bytes")
        if not isinstance(supported_schema_versions, tuple) or not all(
            isinstance(version, Version) for version in supported_schema_versions
        ):
            raise MalformedInputError(
                "supported_schema_versions must be a tuple of Version"
            )
        if not supported_schema_versions or len(set(supported_schema_versions)) != len(
            supported_schema_versions
        ):
            raise MalformedInputError(
                "supported_schema_versions must be non-empty and unique"
            )
        self._secret = secret
        self._supported = supported_schema_versions

    def encode(self, cursor: Cursor) -> str:
        if not isinstance(cursor, Cursor):
            raise MalformedInputError("encode requires a Cursor")
        if cursor.schema_version not in self._supported:
            raise UnsupportedSemanticsError("cursor schema version is unsupported")
        payload = {
            "schema": _version_payload(cursor.schema_version),
            "collection": cursor.collection,
            "sort_key": cursor.sort_key,
            "direction": cursor.direction.value,
            "last": {
                "kind": cursor.last.id.kind.value,
                "value": cursor.last.id.value,
                "version": _version_payload(cursor.last.version),
                "provenance": cursor.last.provenance.record.value,
            },
        }
        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        signature = hmac.new(self._secret, encoded, hashlib.sha256).digest()
        token = f"{_b64encode(encoded)}.{_b64encode(signature)}"
        if len(token) > MAX_CURSOR_TOKEN:
            raise ResourceLimitError(f"cursor token exceeds {MAX_CURSOR_TOKEN} chars")
        return token

    def decode(self, token: str) -> Cursor:
        validate_text(token, owner="cursor token", limit=MAX_CURSOR_TOKEN)
        parts = token.split(".")
        if len(parts) != 2:
            raise MalformedInputError("cursor token must have payload and signature")
        encoded = _b64decode(parts[0])
        signature = _b64decode(parts[1])
        expected = hmac.new(self._secret, encoded, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected):
            raise AdversarialInputError("cursor signature is invalid")
        try:
            payload = json.loads(encoded)
            if not isinstance(payload, dict):
                raise TypeError
            last = payload["last"]
            if not isinstance(last, dict):
                raise TypeError
            schema = _parse_version(payload["schema"])
            cursor = Cursor(
                schema_version=schema,
                collection=payload["collection"],
                sort_key=payload["sort_key"],
                direction=SortDirection(payload["direction"]),
                last=ResourceRevision(
                    id=Id(IdKind(last["kind"]), last["value"]),
                    version=_parse_version(last["version"]),
                    provenance=ProvenanceRef(Id(IdKind.PROVENANCE, last["provenance"])),
                ),
            )
        except (
            KeyError,
            TypeError,
            UnicodeDecodeError,
            ValueError,
            json.JSONDecodeError,
        ) as exc:
            raise MalformedInputError("cursor payload is malformed") from exc
        if cursor.schema_version not in self._supported:
            raise UnsupportedSemanticsError("cursor schema version is unsupported")
        return cursor
