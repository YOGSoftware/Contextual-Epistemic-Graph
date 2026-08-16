"""Repository persistence port.

The storage module defines ports and semantic records only; concrete storage
technology is owned elsewhere (ADR 0004). :class:`RepositoryAdapter` is the
abstract, technology-neutral persistence interface: commands append immutable
records/events/blobs and produce reproducible snapshots; queries return
immutable results. A point lookup of an unrecorded id/version returns ``None``
(abstention: "unknown is valid"); plural projections are reproducible over the
appended records and are non-canonical derived indexes.
"""

from contextlib import AbstractContextManager
from datetime import datetime
from typing import Protocol

from core import Id, ProvenanceRef, Version

from .records import BlobRef, Event, Record, Snapshot

__all__ = ["MigrationAdapter", "RepositoryAdapter", "TransactionalRepositoryAdapter"]


class RepositoryAdapter(Protocol):
    """Technology-neutral, append/version-oriented persistence port.

    Implementations must retain every accepted immutable ``(Id, Version)``
    record/event revision, reject overwrite/deletion and stale appends, keep
    blob content immutable per artifact id, return ``None`` for absent exact and
    latest lookups, and make snapshots reproducible from appended records.
    """

    def append_record(self, record: Record) -> Record: ...

    def append_event(self, event: Event) -> Event: ...

    def put_blob(self, blob: BlobRef) -> BlobRef: ...

    def create_snapshot(
        self,
        id: Id,
        version: Version,
        provenance: ProvenanceRef,
        timestamp: datetime,
    ) -> Snapshot: ...

    def record(self, id: Id, version: Version) -> Record | None: ...

    def latest_record(self, id: Id) -> Record | None: ...

    def record_history(self, id: Id) -> tuple[Record, ...]: ...

    def event(self, id: Id, version: Version) -> Event | None: ...

    def latest_event(self, id: Id) -> Event | None: ...

    def event_history(self, id: Id) -> tuple[Event, ...]: ...

    def blob(self, id: Id) -> BlobRef | None: ...

    def snapshot(self, id: Id, version: Version) -> Snapshot | None: ...

    def latest_snapshot(self, id: Id) -> Snapshot | None: ...

    def snapshot_history(self, id: Id) -> tuple[Snapshot, ...]: ...

    def records(self) -> tuple[Record, ...]: ...

    def events(self) -> tuple[Event, ...]: ...

    def blobs(self) -> tuple[BlobRef, ...]: ...

    def snapshots(self) -> tuple[Snapshot, ...]: ...


class TransactionalRepositoryAdapter(RepositoryAdapter, Protocol):
    """Repository whose commands can be grouped into an atomic unit."""

    def transaction(self) -> AbstractContextManager[RepositoryAdapter]: ...


class MigrationAdapter(Protocol):
    """Explicit, authorized schema migration/rollback boundary."""

    @property
    def schema_version(self) -> int: ...

    def migrate(self, target_version: int | None = None) -> int: ...

    def rollback_schema(self, target_version: int) -> int: ...
