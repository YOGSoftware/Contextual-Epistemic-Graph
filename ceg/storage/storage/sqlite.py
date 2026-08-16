"""Durable SQLite implementation of the CEG repository port."""

from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    StaleVersionError,
    Version,
)

from .auth import AuthorizationPolicy, Principal, StorageAction
from .codecs import CodecRegistry
from .migrations import INITIAL_SCHEMA, MigrationRunner, SchemaMigration
from .records import BlobRef, Event, Record, Snapshot
from .uncertainty import Uncertainty

__all__ = ["SQLiteRepositoryAdapter"]

_VERSION_ORDER = "v_major,v_minor,v_patch"
_VERSION_ORDER_DESC = "v_major DESC,v_minor DESC,v_patch DESC"


def _digest(*values: object) -> str:
    return hashlib.sha256(repr(values).encode("utf-8")).hexdigest()


def _version_values(version: Version) -> tuple[int, int, int]:
    return (version.major, version.minor, version.patch)


def _identity_values(id: Id, version: Version) -> tuple[object, ...]:
    return (id.kind.value, id.value, *_version_values(version))


def _record_semantic_hash(record: Record) -> str:
    return _digest(
        record.id,
        record.version,
        record.provenance,
        record.payload,
        record.uncertainty,
    )


def _event_semantic_hash(event: Event) -> str:
    return _digest(
        event.id,
        event.version,
        event.provenance,
        event.kind,
        event.payload,
        event.uncertainty,
    )


def _blob_semantic_hash(blob: BlobRef) -> str:
    return _digest(
        blob.id,
        blob.algorithm,
        blob.digest,
        blob.size,
        blob.provenance,
        blob.content_type,
        blob.rights,
        blob.uncertainty,
    )


class SQLiteRepositoryAdapter:
    """Transactional durable adapter preserving ADR 0012/0014 semantics.

    The caller supplies an authenticated principal and authorization policy.
    Payload decoding is limited to explicitly registered exact codec versions.
    Every semantic row carries a verification hash; snapshot membership pins
    exact revisions, never a mutable "latest" reference.
    """

    def __init__(
        self,
        database: str | Path,
        *,
        principal: Principal,
        authorization: AuthorizationPolicy,
        codecs: CodecRegistry | None = None,
        migrations: tuple[SchemaMigration, ...] = (INITIAL_SCHEMA,),
        auto_migrate: bool = True,
    ) -> None:
        if not isinstance(database, (str, Path)):
            raise MalformedInputError("database must be a path or ':memory:'")
        self._principal = principal
        self._authorization = authorization
        self._codecs = codecs or CodecRegistry()
        self._connection = sqlite3.connect(str(database), isolation_level=None)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 5000")
        if str(database) != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
            self._connection.execute("PRAGMA synchronous = FULL")
        self._transactions = 0
        self._savepoint_counter = 0
        metadata_count = self._connection.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name IN ('_ceg_migrations','_ceg_migration_events')"
        ).fetchone()[0]
        if metadata_count == 1:
            self._connection.close()
            raise AdversarialInputError(
                "durable storage migration metadata is incomplete"
            )
        if metadata_count == 0:
            self._authorize(StorageAction.MIGRATE)
        self._migrations = MigrationRunner(
            self._connection, migrations, actor=self._principal.id
        )
        if auto_migrate and self._migrations.current_version < len(migrations):
            self.migrate()
        else:
            self._migrations.verify()

    def close(self) -> None:
        if self._transactions:
            raise MalformedInputError("cannot close adapter during a transaction")
        self._connection.close()

    def __enter__(self) -> SQLiteRepositoryAdapter:  # noqa: PYI034
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    @property
    def schema_version(self) -> int:
        self._authorize(StorageAction.READ)
        return self._migrations.current_version

    def migrate(self, target_version: int | None = None) -> int:
        self._authorize(StorageAction.MIGRATE)
        if self._transactions:
            raise MalformedInputError(
                "schema migrations cannot run inside a transaction"
            )
        return self._migrations.migrate(target_version)

    def rollback_schema(self, target_version: int) -> int:
        self._authorize(StorageAction.ROLLBACK)
        if self._transactions:
            raise MalformedInputError("schema rollback cannot run inside a transaction")
        return self._migrations.rollback(target_version)

    @contextmanager
    def transaction(self) -> Iterator[SQLiteRepositoryAdapter]:
        """Commit atomically, or roll back all writes if the block fails."""
        self._authorize(StorageAction.APPEND)
        with self._transaction_scope():
            yield self

    @contextmanager
    def _transaction_scope(self) -> Iterator[None]:
        savepoint: str | None = None
        if self._transactions == 0:
            self._connection.execute("BEGIN IMMEDIATE")
        else:
            self._savepoint_counter += 1
            savepoint = f"ceg_sp_{self._savepoint_counter}"
            self._connection.execute(f"SAVEPOINT {savepoint}")
        self._transactions += 1
        try:
            yield
        except Exception:
            if savepoint is None:
                self._connection.rollback()
            else:
                self._connection.execute(f"ROLLBACK TO {savepoint}")
                self._connection.execute(f"RELEASE {savepoint}")
            raise
        else:
            if savepoint is None:
                self._connection.commit()
            else:
                self._connection.execute(f"RELEASE {savepoint}")
        finally:
            self._transactions -= 1

    @contextmanager
    def _write(self, action: StorageAction = StorageAction.APPEND) -> Iterator[None]:
        self._authorize(action)
        if self._transactions:
            yield
        else:
            with self._transaction_scope():
                yield

    def append_record(self, record: Record) -> Record:
        self._authorize(StorageAction.APPEND)
        if not isinstance(record, Record):
            raise MalformedInputError("append_record expects a Record")
        codec = self._codecs.write_codec
        payload = codec.encode(record.payload)
        content_hash = _digest(
            record.id,
            record.version,
            record.provenance,
            record.timestamp,
            record.payload,
            record.uncertainty,
            codec.name,
            codec.version,
            payload,
        )
        with self._write():
            prior = self._record_row(record.id, record.version)
            if prior is not None:
                result = self._decode_record(prior)
                if _record_semantic_hash(result) == _record_semantic_hash(record):
                    return result
                raise AdversarialInputError(
                    f"immutable revision reused with different content: {record.id}@{record.version}"
                )
            self._reject_stale("records", record.id, record.version)
            self._connection.execute(
                """INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    record.id.kind.value,
                    record.id.value,
                    *_version_values(record.version),
                    record.version.prerelease,
                    record.provenance.record.value,
                    record.timestamp.isoformat(),
                    self._uncertainty(record.uncertainty),
                    codec.name,
                    codec.version,
                    payload,
                    content_hash,
                ),
            )
        return record

    def append_event(self, event: Event) -> Event:
        self._authorize(StorageAction.APPEND)
        if not isinstance(event, Event):
            raise MalformedInputError("append_event expects an Event")
        codec = self._codecs.write_codec if event.payload is not None else None
        payload = codec.encode(event.payload) if codec is not None else None
        content_hash = _digest(
            event.id,
            event.version,
            event.provenance,
            event.timestamp,
            event.kind,
            event.payload,
            event.uncertainty,
            codec.name if codec else None,
            codec.version if codec else None,
            payload,
        )
        with self._write():
            prior = self._event_row(event.id, event.version)
            if prior is not None:
                result = self._decode_event(prior)
                if _event_semantic_hash(result) == _event_semantic_hash(event):
                    return result
                raise AdversarialInputError(
                    f"immutable event revision reused: {event.id}@{event.version}"
                )
            self._reject_stale("events", event.id, event.version)
            self._connection.execute(
                "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    event.id.kind.value,
                    event.id.value,
                    *_version_values(event.version),
                    event.version.prerelease,
                    event.provenance.record.value,
                    event.timestamp.isoformat(),
                    self._uncertainty(event.uncertainty),
                    event.kind,
                    codec.name if codec else None,
                    codec.version if codec else None,
                    payload,
                    content_hash,
                ),
            )
        return event

    def put_blob(self, blob: BlobRef) -> BlobRef:
        self._authorize(StorageAction.APPEND)
        if not isinstance(blob, BlobRef):
            raise MalformedInputError("put_blob expects a BlobRef")
        content_hash = _digest(
            blob.id,
            blob.algorithm,
            blob.digest,
            blob.size,
            blob.provenance,
            blob.timestamp,
            blob.content_type,
            blob.rights,
            blob.uncertainty,
        )
        with self._write():
            prior = self._blob_row(blob.id)
            if prior is not None:
                result = self._decode_blob(prior)
                if _blob_semantic_hash(result) == _blob_semantic_hash(blob):
                    return result
                raise AdversarialInputError(
                    f"blob id reused with different content: {blob.id}"
                )
            self._connection.execute(
                "INSERT INTO blobs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    blob.id.kind.value,
                    blob.id.value,
                    blob.algorithm,
                    blob.digest,
                    blob.size,
                    blob.provenance.record.value,
                    blob.timestamp.isoformat(),
                    blob.content_type,
                    blob.rights,
                    self._uncertainty(blob.uncertainty),
                    content_hash,
                ),
            )
        return blob

    def create_snapshot(
        self,
        id: Id,
        version: Version,
        provenance: ProvenanceRef,
        timestamp: datetime,
    ) -> Snapshot:
        self._authorize(StorageAction.SNAPSHOT)
        if not isinstance(id, Id) or id.kind is not IdKind.SNAPSHOT:
            raise MalformedInputError("snapshot id must be a SNAPSHOT-kind Id")
        if not isinstance(version, Version):
            raise MalformedInputError("snapshot version must be a Version")
        if provenance is None:
            raise MissingProvenanceError("snapshot requires provenance")
        if not isinstance(provenance, ProvenanceRef):
            raise MalformedInputError("snapshot provenance must be a ProvenanceRef")
        if not isinstance(timestamp, datetime):
            raise MalformedInputError("snapshot timestamp must be a datetime")
        with self._write(StorageAction.SNAPSHOT):
            records = tuple(
                self._decode_record(row) for row in self._all_rows("records")
            )
            events = tuple(self._decode_event(row) for row in self._all_rows("events"))
            blobs = tuple(self._decode_blob(row) for row in self._all_rows("blobs"))
            snapshot = Snapshot(
                id=id,
                version=version,
                provenance=provenance,
                timestamp=timestamp,
                records=records,
                events=events,
                blobs=blobs,
                digest=Snapshot.compute_digest(records, events, blobs),
            )
            prior = self._snapshot_row(id, version)
            content_hash = self._snapshot_hash(snapshot)
            if prior is not None:
                result = self._decode_snapshot(prior)
                if self._snapshot_semantic_hash(result) == self._snapshot_semantic_hash(
                    snapshot
                ):
                    return result
                raise AdversarialInputError(
                    f"immutable snapshot revision reused: {id}@{version}"
                )
            self._reject_stale("snapshots", id, version)
            self._connection.execute(
                "INSERT INTO snapshots VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    id.kind.value,
                    id.value,
                    *_version_values(version),
                    version.prerelease,
                    provenance.record.value,
                    timestamp.isoformat(),
                    None,
                    snapshot.digest,
                    content_hash,
                ),
            )
            key = _identity_values(id, version)
            self._insert_snapshot_members("snapshot_records", key, records, True)
            self._insert_snapshot_members("snapshot_events", key, events, True)
            self._insert_snapshot_members("snapshot_blobs", key, blobs, False)
        return snapshot

    def record(self, id: Id, version: Version) -> Record | None:
        self._authorize(StorageAction.READ)
        self._validate_lookup(id, version)
        row = self._record_row(id, version)
        return self._decode_record(row) if row is not None else None

    def latest_record(self, id: Id) -> Record | None:
        self._authorize(StorageAction.READ)
        row = self._latest_row("records", id)
        return self._decode_record(row) if row is not None else None

    def record_history(self, id: Id) -> tuple[Record, ...]:
        self._authorize(StorageAction.READ)
        return tuple(
            self._decode_record(row) for row in self._history_rows("records", id)
        )

    def event(self, id: Id, version: Version) -> Event | None:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.EVENT)
        self._validate_lookup(id, version)
        row = self._event_row(id, version)
        return self._decode_event(row) if row is not None else None

    def latest_event(self, id: Id) -> Event | None:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.EVENT)
        row = self._latest_row("events", id)
        return self._decode_event(row) if row is not None else None

    def event_history(self, id: Id) -> tuple[Event, ...]:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.EVENT)
        return tuple(
            self._decode_event(row) for row in self._history_rows("events", id)
        )

    def blob(self, id: Id) -> BlobRef | None:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.SOURCE)
        row = self._blob_row(id)
        return self._decode_blob(row) if row is not None else None

    def snapshot(self, id: Id, version: Version) -> Snapshot | None:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.SNAPSHOT)
        self._validate_lookup(id, version)
        row = self._snapshot_row(id, version)
        return self._decode_snapshot(row) if row is not None else None

    def latest_snapshot(self, id: Id) -> Snapshot | None:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.SNAPSHOT)
        row = self._latest_row("snapshots", id)
        return self._decode_snapshot(row) if row is not None else None

    def snapshot_history(self, id: Id) -> tuple[Snapshot, ...]:
        self._authorize(StorageAction.READ)
        self._validate_kind(id, IdKind.SNAPSHOT)
        return tuple(
            self._decode_snapshot(row) for row in self._history_rows("snapshots", id)
        )

    def records(self) -> tuple[Record, ...]:
        self._authorize(StorageAction.READ)
        return tuple(self._decode_record(row) for row in self._all_rows("records"))

    def events(self) -> tuple[Event, ...]:
        self._authorize(StorageAction.READ)
        return tuple(self._decode_event(row) for row in self._all_rows("events"))

    def blobs(self) -> tuple[BlobRef, ...]:
        self._authorize(StorageAction.READ)
        return tuple(self._decode_blob(row) for row in self._all_rows("blobs"))

    def snapshots(self) -> tuple[Snapshot, ...]:
        self._authorize(StorageAction.READ)
        return tuple(self._decode_snapshot(row) for row in self._all_rows("snapshots"))

    def _authorize(self, action: StorageAction) -> None:
        self._authorization.authorize(self._principal, action)

    @staticmethod
    def _uncertainty(value: Uncertainty | None) -> str | None:
        return value.reason if value else None

    @staticmethod
    def _decode_uncertainty(value: str | None) -> Uncertainty | None:
        return Uncertainty(value) if value is not None else None

    @staticmethod
    def _row_id(row: sqlite3.Row) -> Id:
        return Id(IdKind(row["id_kind"]), row["id_value"])

    @staticmethod
    def _row_version(row: sqlite3.Row) -> Version:
        return Version(
            row["v_major"], row["v_minor"], row["v_patch"], row["prerelease"]
        )

    @staticmethod
    def _row_provenance(row: sqlite3.Row) -> ProvenanceRef:
        return ProvenanceRef(Id(IdKind.PROVENANCE, row["provenance_id"]))

    def _decode_record(self, row: sqlite3.Row) -> Record:
        payload = self._codecs.resolve(row["codec_name"], row["codec_version"]).decode(
            row["payload"]
        )
        record = Record(
            id=self._row_id(row),
            version=self._row_version(row),
            provenance=self._row_provenance(row),
            timestamp=datetime.fromisoformat(row["timestamp"]),
            payload=payload,
            uncertainty=self._decode_uncertainty(row["uncertainty"]),
        )
        self._verify_hash(
            row,
            _digest(
                record.id,
                record.version,
                record.provenance,
                record.timestamp,
                record.payload,
                record.uncertainty,
                row["codec_name"],
                row["codec_version"],
                row["payload"],
            ),
        )
        return record

    def _decode_event(self, row: sqlite3.Row) -> Event:
        payload = None
        if row["payload"] is not None:
            payload = self._codecs.resolve(
                row["codec_name"], row["codec_version"]
            ).decode(row["payload"])
        event = Event(
            id=self._row_id(row),
            version=self._row_version(row),
            provenance=self._row_provenance(row),
            timestamp=datetime.fromisoformat(row["timestamp"]),
            kind=row["event_kind"],
            payload=payload,
            uncertainty=self._decode_uncertainty(row["uncertainty"]),
        )
        self._verify_hash(
            row,
            _digest(
                event.id,
                event.version,
                event.provenance,
                event.timestamp,
                event.kind,
                event.payload,
                event.uncertainty,
                row["codec_name"],
                row["codec_version"],
                row["payload"],
            ),
        )
        return event

    def _decode_blob(self, row: sqlite3.Row) -> BlobRef:
        blob = BlobRef(
            id=self._row_id(row),
            algorithm=row["algorithm"],
            digest=row["digest"],
            size=row["size"],
            provenance=self._row_provenance(row),
            timestamp=datetime.fromisoformat(row["timestamp"]),
            content_type=row["content_type"],
            rights=row["rights"],
            uncertainty=self._decode_uncertainty(row["uncertainty"]),
        )
        expected = _digest(
            blob.id,
            blob.algorithm,
            blob.digest,
            blob.size,
            blob.provenance,
            blob.timestamp,
            blob.content_type,
            blob.rights,
            blob.uncertainty,
        )
        self._verify_hash(row, expected)
        return blob

    def _decode_snapshot(self, row: sqlite3.Row) -> Snapshot:
        id = self._row_id(row)
        version = self._row_version(row)
        key = _identity_values(id, version)
        records = tuple(
            self._decode_record(item)
            for item in self._snapshot_member_rows(
                "snapshot_records", "records", key, True
            )
        )
        events = tuple(
            self._decode_event(item)
            for item in self._snapshot_member_rows(
                "snapshot_events", "events", key, True
            )
        )
        blobs = tuple(
            self._decode_blob(item)
            for item in self._snapshot_member_rows(
                "snapshot_blobs", "blobs", key, False
            )
        )
        snapshot = Snapshot(
            id=id,
            version=version,
            provenance=self._row_provenance(row),
            timestamp=datetime.fromisoformat(row["timestamp"]),
            records=records,
            events=events,
            blobs=blobs,
            digest=row["digest"],
            uncertainty=self._decode_uncertainty(row["uncertainty"]),
        )
        self._verify_hash(row, self._snapshot_hash(snapshot))
        return snapshot

    @staticmethod
    def _snapshot_hash(snapshot: Snapshot) -> str:
        return _digest(
            snapshot.id,
            snapshot.version,
            snapshot.provenance,
            snapshot.timestamp,
            snapshot.digest,
            snapshot.uncertainty,
        )

    @staticmethod
    def _snapshot_semantic_hash(snapshot: Snapshot) -> str:
        return _digest(
            snapshot.id,
            snapshot.version,
            snapshot.provenance,
            snapshot.digest,
            snapshot.uncertainty,
        )

    @staticmethod
    def _verify_hash(row: sqlite3.Row, expected: str) -> None:
        if row["content_hash"] != expected:
            raise AdversarialInputError(
                "durable storage row failed integrity verification"
            )

    def _record_row(self, id: Id, version: Version) -> sqlite3.Row | None:
        return self._exact_row("records", id, version)

    def _event_row(self, id: Id, version: Version) -> sqlite3.Row | None:
        return self._exact_row("events", id, version)

    def _snapshot_row(self, id: Id, version: Version) -> sqlite3.Row | None:
        return self._exact_row("snapshots", id, version)

    def _blob_row(self, id: Id) -> sqlite3.Row | None:
        return self._connection.execute(
            "SELECT * FROM blobs WHERE id_kind=? AND id_value=?",
            (id.kind.value, id.value),
        ).fetchone()

    def _exact_row(self, table: str, id: Id, version: Version) -> sqlite3.Row | None:
        return self._connection.execute(
            f"SELECT * FROM {table} WHERE id_kind=? AND id_value=? AND v_major=? AND v_minor=? AND v_patch=?",
            _identity_values(id, version),
        ).fetchone()

    def _latest_row(self, table: str, id: Id) -> sqlite3.Row | None:
        self._validate_id(id)
        return self._connection.execute(
            f"SELECT * FROM {table} WHERE id_kind=? AND id_value=? ORDER BY {_VERSION_ORDER_DESC} LIMIT 1",
            (id.kind.value, id.value),
        ).fetchone()

    def _history_rows(self, table: str, id: Id) -> tuple[sqlite3.Row, ...]:
        self._validate_id(id)
        return tuple(
            self._connection.execute(
                f"SELECT * FROM {table} WHERE id_kind=? AND id_value=? ORDER BY {_VERSION_ORDER}",
                (id.kind.value, id.value),
            )
        )

    def _all_rows(self, table: str) -> tuple[sqlite3.Row, ...]:
        if table == "blobs":
            order = "id_kind,id_value"
        else:
            order = f"id_kind,id_value,{_VERSION_ORDER}"
        return tuple(
            self._connection.execute(f"SELECT * FROM {table} ORDER BY {order}")
        )

    def _reject_stale(self, table: str, id: Id, version: Version) -> None:
        latest = self._latest_row(table, id)
        if latest is not None and version < self._row_version(latest):
            raise StaleVersionError(
                f"cannot append stale revision {id}@{version}; latest is {self._row_version(latest)}"
            )

    def _insert_snapshot_members(
        self,
        table: str,
        snapshot_key: tuple[object, ...],
        members: Sequence[object],
        versioned: bool,
    ) -> None:
        for ordinal, member in enumerate(members):
            member_id = member.id  # type: ignore[attr-defined]
            values: tuple[object, ...] = (
                *snapshot_key,
                ordinal,
                member_id.kind.value,
                member_id.value,
            )
            if versioned:
                values += _version_values(member.version)  # type: ignore[attr-defined]
                placeholders = "?,?,?,?,?,?,?,?,?,?,?"
            else:
                placeholders = "?,?,?,?,?,?,?,?"
            self._connection.execute(
                f"INSERT INTO {table} VALUES ({placeholders})", values
            )

    def _snapshot_member_rows(
        self, membership: str, target: str, key: tuple[object, ...], versioned: bool
    ) -> tuple[sqlite3.Row, ...]:
        if versioned:
            join = "t.id_kind=m.member_kind AND t.id_value=m.member_id AND t.v_major=m.member_major AND t.v_minor=m.member_minor AND t.v_patch=m.member_patch"
        else:
            join = "t.id_kind=m.member_kind AND t.id_value=m.member_id"
        return tuple(
            self._connection.execute(
                f"SELECT t.* FROM {membership} m JOIN {target} t ON {join} WHERE m.snapshot_kind=? AND m.snapshot_id=? AND m.snapshot_major=? AND m.snapshot_minor=? AND m.snapshot_patch=? ORDER BY m.ordinal",
                key,
            )
        )

    @staticmethod
    def _validate_id(id: Id) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError("lookup id must be an Id")

    @classmethod
    def _validate_kind(cls, id: Id, kind: IdKind) -> None:
        cls._validate_id(id)
        if id.kind is not kind:
            raise MalformedInputError(f"lookup id must have kind {kind.name}")

    @classmethod
    def _validate_lookup(cls, id: Id, version: Version) -> None:
        cls._validate_id(id)
        if not isinstance(version, Version):
            raise MalformedInputError("lookup version must be a Version")
