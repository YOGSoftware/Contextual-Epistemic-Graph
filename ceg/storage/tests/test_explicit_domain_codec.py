"""Safe explicit domain-codec registration and compatibility tests."""

from dataclasses import dataclass
from enum import Enum

import pytest
from core import Id, IdKind, MalformedInputError, UnsupportedSemanticsError, Version

from storage import ExplicitDomainJsonCodec


class State(Enum):
    OPEN = "open"
    CLOSED = "closed"


@dataclass(frozen=True)
class Envelope:
    id: Id
    version: Version
    state: State
    values: tuple[float, ...]


@dataclass(frozen=True)
class DifferentEnvelope:
    id: Id
    state: State


def codec(types=None) -> ExplicitDomainJsonCodec:
    return ExplicitDomainJsonCodec(
        name="test.domain-json",
        version=1,
        types=types or {"envelope": Envelope, "state": State},
    )


def value() -> Envelope:
    return Envelope(
        id=Id(IdKind.RESULT, "codec-result"),
        version=Version(2, 1, 0),
        state=State.OPEN,
        values=(0.0, -0.0, 0.25),
    )


def test_explicit_domain_codec_roundtrip_is_exact_and_deterministic():
    configured = codec()
    first = configured.encode(value())
    assert first == configured.encode(value())
    assert configured.decode(first) == value()
    assert configured.decode(first).values[1].hex() == (-0.0).hex()  # type: ignore[union-attr]


def test_registry_is_copied_and_exposed_read_only():
    types = {"envelope": Envelope, "state": State}
    configured = codec(types)
    types["different"] = DifferentEnvelope
    assert "different" not in configured.types
    with pytest.raises(TypeError):
        configured.types["different"] = DifferentEnvelope  # type: ignore[index]


def test_unregistered_type_cannot_be_encoded():
    configured = codec()
    with pytest.raises(MalformedInputError, match="not registered"):
        configured.encode(DifferentEnvelope(value().id, State.OPEN))


def test_same_codec_key_with_different_schema_cannot_decode_payload():
    payload = codec().encode(value())
    incompatible = codec({"different": DifferentEnvelope, "state": State})
    with pytest.raises(UnsupportedSemanticsError, match="schema"):
        incompatible.decode(payload)


def test_data_cannot_choose_an_import_or_unregistered_type():
    configured = codec()
    forged = (
        b'{"schema":"'
        + configured.schema_fingerprint.encode("ascii")
        + b'","value":{"$":"domain","type":"os.system","fields":[]}}'
    )
    with pytest.raises(MalformedInputError, match="not registered"):
        configured.decode(forged)


@pytest.mark.parametrize(
    "kwargs",
    (
        {"name": "", "version": 1, "types": {"state": State}},
        {"name": "codec", "version": 0, "types": {"state": State}},
        {"name": "codec", "version": 1, "types": {}},
        {"name": "codec", "version": 1, "types": {"bad": str}},
        {
            "name": "codec",
            "version": 1,
            "types": {"one": State, "two": State},
        },
    ),
)
def test_invalid_registration_is_typed(kwargs):
    with pytest.raises(MalformedInputError):
        ExplicitDomainJsonCodec(**kwargs)
