"""Semantic persistence records for the CEG storage module.

Storage owns technology-neutral persistence records and ports only; concrete
storage technology is out of scope (see ceg/storage/AGENTS.md and ADR 0004).
These are persistence records, distinct from API DTOs and canonical domain
objects: a :class:`Record` is an immutable envelope around an arbitrary domain
payload, an :class:`Event` is an append-only audit event, a :class:`BlobRef`
is a content-addressed reference to an immutable object-storage artifact, and
a :class:`Snapshot` is a reproducible, non-canonical projection of store state.

Invariants preserved here:
- every record/event/snapshot carries an :class:`core.Id`, :class:`core.Version`,
  a :class:`core.ProvenanceRef`, and a UTC timestamp ("auditable, versioned");
- missing provenance is a typed failure (MissingProvenanceError);
- external labels and artifact metadata are treated as untrusted (bounded,
  control-character-free, hex-validated);
- "unknown is valid": abstention is a store query returning ``None``, not an error.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Generic, TypeVar, cast

from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from .uncertainty import Uncertainty

__all__ = ["BlobRef", "Event", "Record", "Snapshot"]

# Resource bounds on external text (denial-of-service guards).
MAX_LABEL_LENGTH = 1_024
MAX_DIGEST_LENGTH = 128
MAX_TEXT_LENGTH = 1_024

_HEX_CHARS = frozenset("0123456789abcdefABCDEF")

T = TypeVar("T")


def _semantic_content(value: object) -> tuple[object, ...]:
    instance = cast(Any, value)
    return tuple(
        getattr(instance, item.name)
        for item in fields(instance)
        if item.name != "timestamp"
    )


def _canonical_value(value: object) -> object:
    """Return a process-stable structural representation for snapshot hashing."""
    if value is None or isinstance(value, (str, int, bool)):
        return (type(value).__name__, value)
    if isinstance(value, float):
        return ("float", value.hex())
    if isinstance(value, bytes):
        return ("bytes", value.hex())
    if isinstance(value, Enum):
        return (
            "enum",
            type(value).__module__,
            type(value).__qualname__,
            _canonical_value(value.value),
        )
    if isinstance(value, datetime):
        return ("datetime", value.isoformat())
    if isinstance(value, tuple):
        return ("tuple", tuple(_canonical_value(item) for item in value))
    if is_dataclass(value) and not isinstance(value, type):
        return (
            "dataclass",
            type(value).__module__,
            type(value).__qualname__,
            tuple(
                (item.name, _canonical_value(getattr(value, item.name)))
                for item in fields(value)
            ),
        )
    raise MalformedInputError(
        f"snapshot content has unsupported value {type(value).__qualname__}"
    )


def _snapshot_digest(
    records: tuple[Record, ...],
    events: tuple[Event, ...],
    blobs: tuple[BlobRef, ...],
) -> str:
    content = tuple(
        _canonical_value(_semantic_content(item))
        for item in (*records, *events, *blobs)
    )
    return hashlib.sha256(repr(content).encode("utf-8")).hexdigest()


def _require_provenance(provenance: ProvenanceRef | None, owner: str) -> ProvenanceRef:
    if provenance is None:
        raise MissingProvenanceError(f"{owner} requires a provenance reference")
    if not isinstance(provenance, ProvenanceRef):
        raise MalformedInputError(
            f"{owner}.provenance must be a ProvenanceRef, got {provenance!r}"
        )
    return provenance


def _require_timestamp(timestamp: object, owner: str) -> None:
    if not isinstance(timestamp, datetime):
        raise MalformedInputError(
            f"{owner}.timestamp must be a datetime, got {timestamp!r}"
        )
    if timestamp.utcoffset() != timedelta(0):
        raise MalformedInputError(f"{owner}.timestamp must be timezone-aware UTC")


def _require_uncertainty(uncertainty: object, owner: str) -> None:
    if uncertainty is not None and not isinstance(uncertainty, Uncertainty):
        raise MalformedInputError(
            f"{owner}.uncertainty must be an Uncertainty or None, got {uncertainty!r}"
        )


def _require_immutable_payload(value: object, owner: str) -> None:
    """Accept bounded structural values that cannot mutate after append."""
    if value is None or isinstance(
        value, (str, bytes, int, float, bool, Enum, Id, Version)
    ):
        return
    if isinstance(value, tuple):
        for item in value:
            _require_immutable_payload(item, owner)
        return
    if isinstance(value, datetime):
        _require_timestamp(value, owner)
        return
    if is_dataclass(value) and not isinstance(value, type):
        params = getattr(type(value), "__dataclass_params__", None)
        if params is None or not params.frozen:
            raise MalformedInputError(f"{owner} must be deeply immutable")
        for item in fields(value):
            _require_immutable_payload(getattr(value, item.name), owner)
        return
    if isinstance(value, ProvenanceRef | Uncertainty):
        return
    raise MalformedInputError(
        f"{owner} must use immutable primitives, tuples, or frozen dataclasses"
    )


@dataclass(frozen=True)
class Record(Generic[T]):
    """An immutable persistence envelope around an arbitrary domain payload.

    The stable identity is ``(id, version)``: the stable :class:`core.Id`
    identifies the domain value, and the :class:`core.Version` identifies the
    immutable revision. The payload is the domain value being persisted; it is
    not a canonical domain object itself.
    """

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    payload: T
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError(f"Record.id must be an Id, got {self.id!r}")
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"Record.version must be a Version, got {self.version!r}"
            )
        _require_provenance(self.provenance, "Record")
        _require_timestamp(self.timestamp, "Record")
        if self.payload is None:
            raise MalformedInputError("Record.payload must not be None")
        _require_immutable_payload(self.payload, "Record.payload")
        payload_id = getattr(self.payload, "id", None)
        payload_version = getattr(self.payload, "version", None)
        if payload_id is not None and payload_id != self.id:
            raise MalformedInputError("Record.id must match its identified payload")
        if payload_version is not None and payload_version != self.version:
            raise MalformedInputError("Record.version must match its versioned payload")
        _require_uncertainty(self.uncertainty, "Record")


@dataclass(frozen=True)
class Event:
    """An immutable, append-only audit event.

    An event records a transition (e.g. an append, a blob put, a snapshot) for
    auditability. ``kind`` is an external label naming the event type and is
    treated as untrusted. ``payload`` is optional event data. Events are never
    overwritten or deleted; replaying equal content at the same ``(id, version)``
    is an idempotent replay.
    """

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    kind: str
    payload: object | None = None
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError(f"Event.id must be an Id, got {self.id!r}")
        if self.id.kind is not IdKind.EVENT:
            raise MalformedInputError("Event.id must be an EVENT-kind Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"Event.version must be a Version, got {self.version!r}"
            )
        _require_provenance(self.provenance, "Event")
        _require_timestamp(self.timestamp, "Event")
        if not isinstance(self.kind, str):
            raise MalformedInputError(f"Event.kind must be a str, got {self.kind!r}")
        if self.kind == "":
            raise MalformedInputError("Event.kind must not be empty")
        if len(self.kind) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Event.kind exceeds {MAX_LABEL_LENGTH} chars")
        if self.payload is not None:
            _require_immutable_payload(self.payload, "Event.payload")
        _require_uncertainty(self.uncertainty, "Event")


@dataclass(frozen=True)
class BlobRef:
    """A content-addressed reference to an immutable object-storage artifact.

    Large source artifacts are stored as immutable content (DATABASE.md): the
    ``digest`` (a hex content hash under ``algorithm``) verifies content, and
    ``size`` is the content length in bytes. ``rights`` carries provenance-ish
    rights/license metadata. ``provenance`` records the source of the artifact.
    """

    id: Id
    algorithm: str
    digest: str
    size: int
    provenance: ProvenanceRef
    timestamp: datetime
    content_type: str | None = None
    rights: str | None = None
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError(f"BlobRef.id must be an Id, got {self.id!r}")
        if self.id.kind is not IdKind.SOURCE:
            raise MalformedInputError("BlobRef.id must be a SOURCE-kind Id")
        if not isinstance(self.algorithm, str) or self.algorithm == "":
            raise MalformedInputError(
                f"BlobRef.algorithm must be a non-empty str, got {self.algorithm!r}"
            )
        if len(self.algorithm) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"BlobRef.algorithm exceeds {MAX_TEXT_LENGTH} chars"
            )
        if not isinstance(self.digest, str) or self.digest == "":
            raise MalformedInputError(
                f"BlobRef.digest must be a non-empty str, got {self.digest!r}"
            )
        if len(self.digest) > MAX_DIGEST_LENGTH:
            raise ResourceLimitError(
                f"BlobRef.digest exceeds {MAX_DIGEST_LENGTH} chars"
            )
        if any(ch not in _HEX_CHARS for ch in self.digest):
            raise MalformedInputError("BlobRef.digest must be lowercase/uppercase hex")
        if (
            isinstance(self.size, bool)
            or not isinstance(self.size, int)
            or self.size < 0
        ):
            raise MalformedInputError(
                f"BlobRef.size must be a non-negative int, got {self.size!r}"
            )
        _require_provenance(self.provenance, "BlobRef")
        _require_timestamp(self.timestamp, "BlobRef")
        for name, value in (
            ("content_type", self.content_type),
            ("rights", self.rights),
        ):
            if value is not None and not isinstance(value, str):
                raise MalformedInputError(
                    f"BlobRef.{name} must be a str or None, got {value!r}"
                )
            if value is not None and len(value) > MAX_TEXT_LENGTH:
                raise ResourceLimitError(
                    f"BlobRef.{name} exceeds {MAX_TEXT_LENGTH} chars"
                )
        _require_uncertainty(self.uncertainty, "BlobRef")


@dataclass(frozen=True)
class Snapshot:
    """A reproducible, non-canonical projection of store state.

    A snapshot captures the records, events, and blobs present at a point in
    time, plus a deterministic ``digest`` fingerprint so reproducibility can be
    verified. Snapshots are derived indexes: they are reproducible from the
    appended records and are never the canonical source of truth.
    """

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    records: tuple[Record, ...]
    events: tuple[Event, ...]
    blobs: tuple[BlobRef, ...]
    digest: str
    uncertainty: Uncertainty | None = None

    @staticmethod
    def compute_digest(
        records: tuple[Record, ...],
        events: tuple[Event, ...],
        blobs: tuple[BlobRef, ...],
    ) -> str:
        """Compute the canonical fingerprint for the supplied snapshot content."""
        return _snapshot_digest(records, events, blobs)

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError(f"Snapshot.id must be an Id, got {self.id!r}")
        if self.id.kind is not IdKind.SNAPSHOT:
            raise MalformedInputError("Snapshot.id must be a SNAPSHOT-kind Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"Snapshot.version must be a Version, got {self.version!r}"
            )
        _require_provenance(self.provenance, "Snapshot")
        _require_timestamp(self.timestamp, "Snapshot")
        if not isinstance(self.records, tuple):
            raise MalformedInputError(
                f"Snapshot.records must be a tuple, got {self.records!r}"
            )
        if not all(isinstance(record, Record) for record in self.records):
            raise MalformedInputError("Snapshot.records must contain only Record")
        if not isinstance(self.events, tuple):
            raise MalformedInputError(
                f"Snapshot.events must be a tuple, got {self.events!r}"
            )
        if not all(isinstance(event, Event) for event in self.events):
            raise MalformedInputError("Snapshot.events must contain only Event")
        if not isinstance(self.blobs, tuple):
            raise MalformedInputError(
                f"Snapshot.blobs must be a tuple, got {self.blobs!r}"
            )
        if not all(isinstance(blob, BlobRef) for blob in self.blobs):
            raise MalformedInputError("Snapshot.blobs must contain only BlobRef")
        if not isinstance(self.digest, str) or self.digest == "":
            raise MalformedInputError(
                f"Snapshot.digest must be a non-empty str, got {self.digest!r}"
            )
        if len(self.digest) != 64 or any(ch not in _HEX_CHARS for ch in self.digest):
            raise MalformedInputError(
                "Snapshot.digest must be a 64-character hex digest"
            )
        expected = self.compute_digest(self.records, self.events, self.blobs)
        if self.digest != expected:
            raise MalformedInputError("Snapshot.digest does not match its content")
        _require_uncertainty(self.uncertainty, "Snapshot")
