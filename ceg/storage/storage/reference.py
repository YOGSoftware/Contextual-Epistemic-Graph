"""Reference in-memory repository adapter with immutable revision histories.

The adapter distinguishes a stable :class:`core.Id` from an immutable
``(Id, Version)`` revision, mirroring the provenance reference store's uniform
append policy (ADR 0012): replaying equal content at the same revision is
idempotent, conflicting content at that revision is tampering, and appending a
version older than the current latest revision is a typed stale-version error.
Only a strictly newer version extends a history; no revision is overwritten.

Blobs are immutable content per artifact id: re-putting equal content is an
idempotent replay and re-putting different content under the same id is
tampering. Snapshots are derived, reproducible projections: their deterministic
digest is computed over the current appended content, so re-snapshotting an
unchanged store yields the same digest and idempotently replays.

Absent exact/latest lookups return ``None`` and absent histories return empty
tuples ("unknown is valid"); a capacity bound raises ``ResourceLimitError``.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from datetime import datetime
from typing import Any, Protocol, TypeVar

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .records import BlobRef, Event, Record, Snapshot

__all__ = ["InMemoryRepositoryAdapter"]

MAX_RECORDS = 100_000


class _Revisioned(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def version(self) -> Version: ...


T = TypeVar("T", bound=_Revisioned)
RevisionTable = dict[Id, dict[Version, T]]


def _content_key(record: Any) -> tuple[object, ...]:
    """Return semantic content identity, excluding the recording timestamp."""
    names = tuple(f.name for f in fields(record) if f.name != "timestamp")
    return tuple(getattr(record, name) for name in names)


def _revision_key(record: Any) -> tuple[str, str, Version]:
    return (record.id.kind.value, record.id.value, record.version)


def _revision_order(values: Any) -> tuple[Any, ...]:
    return tuple(sorted(values, key=_revision_key))


@dataclass
class InMemoryRepositoryAdapter:
    """Append-only, revision-aware in-memory reference implementation."""

    _records: RevisionTable[Record] = field(default_factory=dict)
    _events: RevisionTable[Event] = field(default_factory=dict)
    _blobs: dict[Id, BlobRef] = field(default_factory=dict)
    _snapshots: RevisionTable[Snapshot] = field(default_factory=dict)
    _count: int = 0

    def _guard_capacity(self) -> None:
        if self._count >= MAX_RECORDS:
            raise ResourceLimitError(
                f"repository store exceeds {MAX_RECORDS} records/events/blobs"
            )

    def _append(self, table: RevisionTable[T], record: T) -> T:
        id = record.id
        version = record.version
        history = table.get(id)
        if history is not None and version in history:
            prior = history[version]
            if _content_key(record) == _content_key(prior):
                return prior
            raise AdversarialInputError(
                f"immutable revision reused with different content: {id}@{version}"
            )
        if history is not None:
            latest_version = next(reversed(history))
            if version < latest_version:
                raise StaleVersionError(
                    f"cannot append stale revision {id}@{version}; "
                    f"latest is {latest_version}"
                )
        self._guard_capacity()
        table.setdefault(id, {})[version] = record
        self._count += 1
        return record

    def append_record(self, record: Record) -> Record:
        if not isinstance(record, Record):
            raise MalformedInputError(f"append_record expects a Record, got {record!r}")
        return self._append(self._records, record)

    def append_event(self, event: Event) -> Event:
        if not isinstance(event, Event):
            raise MalformedInputError(f"append_event expects an Event, got {event!r}")
        self._validate_record_id(event.id, IdKind.EVENT, "event")
        return self._append(self._events, event)

    def put_blob(self, blob: BlobRef) -> BlobRef:
        if not isinstance(blob, BlobRef):
            raise MalformedInputError(f"put_blob expects a BlobRef, got {blob!r}")
        self._validate_record_id(blob.id, IdKind.SOURCE, "blob")
        existing = self._blobs.get(blob.id)
        if existing is not None:
            if _content_key(existing) == _content_key(blob):
                return existing
            raise AdversarialInputError(
                f"blob id reused with different content: {blob.id}"
            )
        self._guard_capacity()
        self._blobs[blob.id] = blob
        self._count += 1
        return blob

    def create_snapshot(
        self,
        id: Id,
        version: Version,
        provenance: ProvenanceRef,
        timestamp: datetime,
    ) -> Snapshot:
        if not isinstance(id, Id):
            raise MalformedInputError(f"create_snapshot id must be an Id, got {id!r}")
        if id.kind is not IdKind.SNAPSHOT:
            raise MalformedInputError(
                f"create_snapshot id must be a SNAPSHOT-kind Id, got {id.kind}"
            )
        if not isinstance(version, Version):
            raise MalformedInputError(
                f"create_snapshot version must be a Version, got {version!r}"
            )
        if provenance is None:
            raise MissingProvenanceError(
                "create_snapshot requires a provenance reference"
            )
        if not isinstance(provenance, ProvenanceRef):
            raise MalformedInputError(
                f"create_snapshot provenance must be a ProvenanceRef, "
                f"got {provenance!r}"
            )
        if not isinstance(timestamp, datetime):
            raise MalformedInputError(
                f"create_snapshot timestamp must be a datetime, got {timestamp!r}"
            )
        records = _revision_order(self._all(self._records))
        events = _revision_order(self._all(self._events))
        blobs = tuple(sorted(self._blobs.values(), key=lambda b: b.id.value))
        digest = Snapshot.compute_digest(records, events, blobs)
        snapshot = Snapshot(
            id=id,
            version=version,
            provenance=provenance,
            timestamp=timestamp,
            records=records,
            events=events,
            blobs=blobs,
            digest=digest,
        )
        return self._append(self._snapshots, snapshot)

    def record(self, id: Id, version: Version) -> Record | None:
        self._validate_lookup_id(id)
        self._validate_version(version)
        return self._records.get(id, {}).get(version)

    def latest_record(self, id: Id) -> Record | None:
        self._validate_lookup_id(id)
        history = self._records.get(id)
        return next(reversed(history.values())) if history else None

    def record_history(self, id: Id) -> tuple[Record, ...]:
        self._validate_lookup_id(id)
        return tuple(self._records.get(id, {}).values())

    def event(self, id: Id, version: Version) -> Event | None:
        return self._exact(self._events, id, version, IdKind.EVENT)

    def latest_event(self, id: Id) -> Event | None:
        return self._latest(self._events, id, IdKind.EVENT)

    def event_history(self, id: Id) -> tuple[Event, ...]:
        return self._history(self._events, id, IdKind.EVENT)

    def blob(self, id: Id) -> BlobRef | None:
        self._validate_record_id(id, IdKind.SOURCE, "blob")
        return self._blobs.get(id)

    def snapshot(self, id: Id, version: Version) -> Snapshot | None:
        return self._exact(self._snapshots, id, version, IdKind.SNAPSHOT)

    def latest_snapshot(self, id: Id) -> Snapshot | None:
        return self._latest(self._snapshots, id, IdKind.SNAPSHOT)

    def snapshot_history(self, id: Id) -> tuple[Snapshot, ...]:
        return self._history(self._snapshots, id, IdKind.SNAPSHOT)

    def records(self) -> tuple[Record, ...]:
        return _revision_order(self._all(self._records))

    def events(self) -> tuple[Event, ...]:
        return _revision_order(self._all(self._events))

    def blobs(self) -> tuple[BlobRef, ...]:
        return tuple(sorted(self._blobs.values(), key=lambda b: b.id.value))

    def snapshots(self) -> tuple[Snapshot, ...]:
        return _revision_order(self._all(self._snapshots))

    @staticmethod
    def _validate_lookup_id(id: Id) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError(f"lookup id must be an Id, got {id!r}")

    @staticmethod
    def _validate_record_id(id: Id, expected: IdKind, owner: str) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError(f"{owner} id must be an Id, got {id!r}")
        if id.kind is not expected:
            raise MalformedInputError(
                f"{owner} id must be a {expected.name}-kind Id, got {id.kind}"
            )

    @staticmethod
    def _validate_version(version: Version) -> None:
        if not isinstance(version, Version):
            raise MalformedInputError(
                f"lookup version must be a Version, got {version!r}"
            )

    def _exact(
        self,
        table: RevisionTable[T],
        id: Id,
        version: Version,
        expected: IdKind,
    ) -> T | None:
        self._validate_record_id(id, expected, "lookup")
        self._validate_version(version)
        return table.get(id, {}).get(version)

    def _latest(
        self,
        table: RevisionTable[T],
        id: Id,
        expected: IdKind,
    ) -> T | None:
        self._validate_record_id(id, expected, "lookup")
        history = table.get(id)
        return next(reversed(history.values())) if history else None

    def _history(
        self,
        table: RevisionTable[T],
        id: Id,
        expected: IdKind,
    ) -> tuple[T, ...]:
        self._validate_record_id(id, expected, "lookup")
        return tuple(table.get(id, {}).values())

    @staticmethod
    def _all(table: RevisionTable[T]) -> tuple[T, ...]:
        return tuple(
            record for history in table.values() for record in history.values()
        )
