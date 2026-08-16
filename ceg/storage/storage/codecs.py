"""Version-pinned, safe payload codecs for durable persistence."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    UnsupportedSemanticsError,
    Version,
)

from .uncertainty import Uncertainty

__all__ = ["CodecRegistry", "PayloadCodec", "StructuralJsonCodec"]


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
