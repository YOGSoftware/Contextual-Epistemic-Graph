"""Version-pinned, safe payload codecs for durable persistence."""

from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime
from enum import Enum
from types import MappingProxyType
from typing import Any, Protocol, cast

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    UnsupportedSemanticsError,
    Version,
)

from .uncertainty import Uncertainty

__all__ = [
    "CodecRegistry",
    "ExplicitDomainJsonCodec",
    "PayloadCodec",
    "StructuralJsonCodec",
]

MAX_CODEC_NAME_LENGTH = 256
MAX_DOMAIN_TYPES = 512
MAX_PAYLOAD_BYTES = 16 * 1024 * 1024
MAX_CODEC_DEPTH = 128


class PayloadCodec(Protocol):
    """A codec identified by an immutable name/version compatibility key."""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> int: ...

    def encode(self, value: object) -> bytes: ...

    def decode(self, payload: bytes) -> object: ...


@dataclass(frozen=True)
class StructuralJsonCodec:
    """Canonical JSON for supported immutable structural values.

    No imports or constructors named by persisted data are executed. Domain
    dataclasses need an explicitly registered application codec.
    """

    name: str = "ceg.structural-json"
    version: int = 1

    def encode(self, value: object) -> bytes:
        try:
            document = self._pack(value)
            return json.dumps(
                document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise MalformedInputError(
                f"payload cannot be encoded safely: {exc}"
            ) from exc

    def decode(self, payload: bytes) -> object:
        if not isinstance(payload, bytes):
            raise MalformedInputError("encoded payload must be bytes")
        try:
            return self._unpack(json.loads(payload.decode("utf-8")))
        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise MalformedInputError(
                f"invalid structural JSON payload: {exc}"
            ) from exc

    @classmethod
    def _pack(cls, value: object) -> object:
        if value is None or isinstance(value, (str, int, bool)):
            return value
        if isinstance(value, float):
            return {"$": "float", "value": value.hex()}
        if isinstance(value, bytes):
            return {"$": "bytes", "value": base64.b64encode(value).decode("ascii")}
        if isinstance(value, datetime):
            return {"$": "datetime", "value": value.isoformat()}
        if isinstance(value, Id):
            return {"$": "id", "kind": value.kind.value, "value": value.value}
        if isinstance(value, Version):
            return {
                "$": "version",
                "major": value.major,
                "minor": value.minor,
                "patch": value.patch,
                "prerelease": value.prerelease,
            }
        if isinstance(value, ProvenanceRef):
            return {"$": "provenance", "record": cls._pack(value.record)}
        if isinstance(value, Uncertainty):
            return {"$": "uncertainty", "reason": value.reason}
        if isinstance(value, tuple):
            return {"$": "tuple", "items": [cls._pack(item) for item in value]}
        if isinstance(value, Enum):
            raise MalformedInputError(
                "arbitrary enums require an explicitly registered domain codec"
            )
        raise MalformedInputError(
            f"type {type(value).__qualname__} requires an explicit payload codec"
        )

    @classmethod
    def _unpack(cls, value: object) -> object:
        if value is None or isinstance(value, (str, int, bool)):
            return value
        if isinstance(value, list):
            raise TypeError("untagged arrays are not supported")
        if not isinstance(value, dict) or "$" not in value:
            raise ValueError("objects must have a known type tag")
        tag = value["$"]
        if tag == "float":
            return float.fromhex(value["value"])
        if tag == "bytes":
            return base64.b64decode(value["value"], validate=True)
        if tag == "datetime":
            return datetime.fromisoformat(value["value"])
        if tag == "id":
            return Id(IdKind(value["kind"]), value["value"])
        if tag == "version":
            return Version(
                value["major"], value["minor"], value["patch"], value["prerelease"]
            )
        if tag == "provenance":
            record = cls._unpack(value["record"])
            if not isinstance(record, Id):
                raise ValueError("provenance record must decode to Id")
            return ProvenanceRef(record)
        if tag == "uncertainty":
            return Uncertainty(value["reason"])
        if tag == "tuple":
            return tuple(cls._unpack(item) for item in value["items"])
        raise ValueError(f"unknown structural JSON tag {tag!r}")


class ExplicitDomainJsonCodec:
    """Canonical JSON for an explicit, immutable domain-type allowlist.

    Persisted data can instantiate only types supplied by the application at
    codec construction.  The payload never names an import path, no reflective
    type discovery occurs, and a fingerprint binds the codec version to the
    registered dataclass fields and enum values (ADR 0021).
    """

    def __init__(
        self,
        *,
        name: str,
        version: int,
        types: Mapping[str, type[object]],
    ) -> None:
        if not isinstance(name, str) or not name or len(name) > MAX_CODEC_NAME_LENGTH:
            raise MalformedInputError(
                f"codec name must be non-empty and at most {MAX_CODEC_NAME_LENGTH} chars"
            )
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise MalformedInputError("codec version must be a positive int")
        if not isinstance(types, Mapping) or not types:
            raise MalformedInputError(
                "explicit codec types must be a non-empty mapping"
            )
        if len(types) > MAX_DOMAIN_TYPES:
            raise MalformedInputError(
                f"explicit codec exceeds {MAX_DOMAIN_TYPES} registered types"
            )

        copied: dict[str, type[object]] = {}
        reverse: dict[type[object], str] = {}
        for tag, domain_type in types.items():
            if not isinstance(tag, str) or not tag or len(tag) > MAX_CODEC_NAME_LENGTH:
                raise MalformedInputError(
                    "domain type tags must be non-empty bounded strings"
                )
            if not isinstance(domain_type, type) or not (
                is_dataclass(domain_type) or issubclass(domain_type, Enum)
            ):
                raise MalformedInputError(
                    "registered domain types must be dataclass or Enum classes"
                )
            if domain_type in reverse:
                raise MalformedInputError(
                    "a domain type cannot be registered under multiple tags"
                )
            copied[tag] = domain_type
            reverse[domain_type] = tag

        self._name = name
        self._version = version
        self._types = MappingProxyType(dict(sorted(copied.items())))
        self._reverse = MappingProxyType(reverse)
        self._schema = self._schema_fingerprint()

    @property
    def name(self) -> str:
        return self._name

    @property
    def version(self) -> int:
        return self._version

    @property
    def schema_fingerprint(self) -> str:
        return self._schema

    @property
    def types(self) -> Mapping[str, type[object]]:
        return self._types

    def _schema_fingerprint(self) -> str:
        shapes: list[object] = []
        for tag, domain_type in self._types.items():
            if issubclass(domain_type, Enum):
                shape: object = [
                    "enum",
                    [[member.name, repr(member.value)] for member in domain_type],
                ]
            else:
                dataclass_type = cast(Any, domain_type)
                shape = [
                    "dataclass",
                    [field.name for field in fields(dataclass_type)],
                ]
            shapes.append([tag, shape])
        canonical = json.dumps(
            [self.name, self.version, shapes],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()

    def encode(self, value: object) -> bytes:
        try:
            document = {
                "schema": self.schema_fingerprint,
                "value": self._pack(value, depth=0),
            }
            payload = json.dumps(
                document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise MalformedInputError(
                f"domain payload cannot be encoded safely: {exc}"
            ) from exc
        if len(payload) > MAX_PAYLOAD_BYTES:
            raise MalformedInputError(
                f"encoded payload exceeds {MAX_PAYLOAD_BYTES} bytes"
            )
        return payload

    def decode(self, payload: bytes) -> object:
        if not isinstance(payload, bytes):
            raise MalformedInputError("encoded payload must be bytes")
        if len(payload) > MAX_PAYLOAD_BYTES:
            raise MalformedInputError(
                f"encoded payload exceeds {MAX_PAYLOAD_BYTES} bytes"
            )
        try:
            document = json.loads(payload.decode("utf-8"))
            if not isinstance(document, dict) or set(document) != {"schema", "value"}:
                raise ValueError("domain payload envelope is malformed")
            if document["schema"] != self.schema_fingerprint:
                raise UnsupportedSemanticsError(
                    "domain payload schema does not match the explicit codec registry"
                )
            return self._unpack(document["value"], depth=0)
        except UnsupportedSemanticsError:
            raise
        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise MalformedInputError(f"invalid domain JSON payload: {exc}") from exc

    def _pack(self, value: object, *, depth: int) -> object:
        if depth > MAX_CODEC_DEPTH:
            raise MalformedInputError("domain payload nesting limit exceeded")
        if value is None or isinstance(value, (str, int, bool)):
            return value
        if isinstance(value, float):
            return {"$": "float", "value": value.hex()}
        if isinstance(value, bytes):
            return {"$": "bytes", "value": base64.b64encode(value).decode("ascii")}
        if isinstance(value, datetime):
            return {"$": "datetime", "value": value.isoformat()}
        if isinstance(value, Id):
            return {"$": "id", "kind": value.kind.value, "value": value.value}
        if isinstance(value, Version):
            return {
                "$": "version",
                "major": value.major,
                "minor": value.minor,
                "patch": value.patch,
                "prerelease": value.prerelease,
            }
        if isinstance(value, ProvenanceRef):
            return {
                "$": "provenance",
                "record": self._pack(value.record, depth=depth + 1),
            }
        if isinstance(value, Uncertainty):
            return {"$": "uncertainty", "reason": value.reason}
        if isinstance(value, tuple):
            return {
                "$": "tuple",
                "items": [self._pack(item, depth=depth + 1) for item in value],
            }

        domain_type = type(value)
        tag = self._reverse.get(domain_type)
        if tag is None:
            raise MalformedInputError(
                f"type {domain_type.__qualname__} is not registered for this codec"
            )
        if isinstance(value, Enum):
            return {
                "$": "enum",
                "type": tag,
                "name": value.name,
            }
        return {
            "$": "domain",
            "type": tag,
            "fields": [
                [field.name, self._pack(getattr(value, field.name), depth=depth + 1)]
                for field in fields(cast(Any, value))
            ],
        }

    def _unpack(self, value: object, *, depth: int) -> object:
        if depth > MAX_CODEC_DEPTH:
            raise MalformedInputError("domain payload nesting limit exceeded")
        if value is None or isinstance(value, (str, int, bool)):
            return value
        if isinstance(value, list):
            raise TypeError("untagged arrays are not supported")
        if not isinstance(value, dict) or "$" not in value:
            raise ValueError("objects must have a known type tag")
        tag = value["$"]
        if tag == "float":
            return float.fromhex(value["value"])
        if tag == "bytes":
            return base64.b64decode(value["value"], validate=True)
        if tag == "datetime":
            return datetime.fromisoformat(value["value"])
        if tag == "id":
            return Id(IdKind(value["kind"]), value["value"])
        if tag == "version":
            return Version(
                value["major"], value["minor"], value["patch"], value["prerelease"]
            )
        if tag == "provenance":
            record = self._unpack(value["record"], depth=depth + 1)
            if not isinstance(record, Id):
                raise ValueError("provenance record must decode to Id")
            return ProvenanceRef(record)
        if tag == "uncertainty":
            return Uncertainty(value["reason"])
        if tag == "tuple":
            return tuple(self._unpack(item, depth=depth + 1) for item in value["items"])
        if tag not in ("domain", "enum"):
            raise ValueError(f"unknown domain JSON tag {tag!r}")
        type_tag = value["type"]
        domain_type = self._types.get(type_tag)
        if domain_type is None:
            raise ValueError(f"domain type tag is not registered: {type_tag!r}")
        if tag == "enum":
            if not issubclass(domain_type, Enum):
                raise ValueError("registered type is not an enum")
            return domain_type[value["name"]]
        if issubclass(domain_type, Enum) or not is_dataclass(domain_type):
            raise ValueError("registered type is not a dataclass")
        encoded_fields = value["fields"]
        if not isinstance(encoded_fields, list) or not all(
            isinstance(item, list) and len(item) == 2 and isinstance(item[0], str)
            for item in encoded_fields
        ):
            raise ValueError("domain fields are malformed")
        expected = [field.name for field in fields(domain_type)]
        observed = [item[0] for item in encoded_fields]
        if observed != expected:
            raise ValueError("domain fields do not match the registered schema")
        kwargs = {
            field_name: self._unpack(field_value, depth=depth + 1)
            for field_name, field_value in encoded_fields
        }
        return domain_type(**kwargs)


class CodecRegistry:
    """Exact-version codec registry; persisted versions are never guessed."""

    def __init__(self, write_codec: PayloadCodec | None = None) -> None:
        codec = write_codec or StructuralJsonCodec()
        self._codecs: dict[tuple[str, int], PayloadCodec] = {}
        self.register(codec)
        self._write_key = (codec.name, codec.version)

    def register(self, codec: PayloadCodec) -> None:
        name = getattr(codec, "name", None)
        version = getattr(codec, "version", None)
        if (
            not isinstance(name, str)
            or not name
            or isinstance(version, bool)
            or not isinstance(version, int)
            or version < 1
        ):
            raise MalformedInputError(
                "codec requires a non-empty name and positive version"
            )
        key = (name, version)
        if key in self._codecs and self._codecs[key] is not codec:
            raise MalformedInputError(f"codec already registered: {name}@{version}")
        self._codecs[key] = codec

    @property
    def write_codec(self) -> PayloadCodec:
        return self._codecs[self._write_key]

    def resolve(self, name: str, version: int) -> PayloadCodec:
        try:
            return self._codecs[(name, version)]
        except KeyError as exc:
            raise UnsupportedSemanticsError(
                f"payload codec is not registered: {name}@{version}"
            ) from exc
