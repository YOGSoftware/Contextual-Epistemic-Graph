from __future__ import annotations

import base64
import hashlib
import hmac
from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    MalformedInputError,
    UnsupportedSemanticsError,
    Version,
)

from api import Cursor, CursorCodec, SortDirection

from .conftest import V1, revision

SECRET = b"cursor-test-secret-is-at-least-thirty-two-bytes"


def codec(*versions: Version) -> CursorCodec:
    return CursorCodec(SECRET, supported_schema_versions=versions or (V1,))


def cursor() -> Cursor:
    return Cursor(
        schema_version=V1,
        collection="claims",
        sort_key="updated_at,id",
        direction=SortDirection.ASCENDING,
        last=revision("cursor-claim", Version(7)),
    )


def test_cursor_roundtrip_is_deterministic_and_exact() -> None:
    value = cursor()
    token = codec().encode(value)
    assert token == codec().encode(value)
    restored = codec().decode(token)
    assert restored == value
    assert restored.last.version == Version(7)
    assert restored.last.provenance == value.last.provenance


def test_cursor_tamper_and_wrong_key_are_adversarial() -> None:
    token = codec().encode(cursor())
    payload, signature = token.split(".")
    replacement = "A" if payload[-1] != "A" else "B"
    tampered = f"{payload[:-1]}{replacement}.{signature}"
    with pytest.raises(AdversarialInputError, match="signature"):
        codec().decode(tampered)
    with pytest.raises(AdversarialInputError, match="signature"):
        CursorCodec(
            b"different-secret-is-also-at-least-thirty-two-bytes",
            supported_schema_versions=(V1,),
        ).decode(token)


@pytest.mark.parametrize("token", ("", "not-a-token", "a.b.c", "?.?"))
def test_malformed_cursor_tokens_are_typed(token: str) -> None:
    with pytest.raises(MalformedInputError):
        codec().decode(token)


def test_cursor_schema_compatibility_is_explicit() -> None:
    value = replace(cursor(), schema_version=Version(2))
    with pytest.raises(UnsupportedSemanticsError):
        codec().encode(value)
    token = codec(Version(2)).encode(value)
    with pytest.raises(UnsupportedSemanticsError):
        codec(V1).decode(token)


def test_signed_non_utf8_cursor_payload_is_typed_malformed_input() -> None:
    payload = b"\xff"
    encoded = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    signature = hmac.new(SECRET, payload, hashlib.sha256).digest()
    signed = base64.urlsafe_b64encode(signature).decode("ascii").rstrip("=")
    with pytest.raises(MalformedInputError, match="payload"):
        codec().decode(f"{encoded}.{signed}")


def test_cursor_secret_and_constructor_are_bounded() -> None:
    with pytest.raises(MalformedInputError, match="32 bytes"):
        CursorCodec(b"short", supported_schema_versions=(V1,))
    with pytest.raises(MalformedInputError, match="non-empty"):
        CursorCodec(SECRET, supported_schema_versions=())
    with pytest.raises(MalformedInputError, match="SortDirection"):
        replace(cursor(), direction="ascending")  # type: ignore[arg-type]
