"""Transactional, checksum-verified schema migration contracts."""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    StaleVersionError,
)

__all__ = ["INITIAL_SCHEMA", "MigrationRunner", "SchemaMigration"]


@dataclass(frozen=True)
class SchemaMigration:
    """One reversible schema transition with a stable content checksum."""

    version: int
    name: str
    provenance: ProvenanceRef
    apply_statements: tuple[str, ...]
    rollback_statements: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            isinstance(self.version, bool)
            or not isinstance(self.version, int)
            or self.version < 1
        ):
            raise MalformedInputError("migration version must be a positive integer")
        if not isinstance(self.name, str) or not self.name:
            raise MalformedInputError("migration name must be non-empty")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError("migration provenance must be a ProvenanceRef")
        if not self.apply_statements or not self.rollback_statements:
            raise MalformedInputError(
                "migration must define apply and rollback statements"
            )

    @property
    def checksum(self) -> str:
        body = repr(
            (
                self.version,
                self.name,
                self.provenance,
                self.apply_statements,
                self.rollback_statements,
            )
        ).encode("utf-8")
        return hashlib.sha256(body).hexdigest()


INITIAL_SCHEMA = SchemaMigration(
    version=1,
    name="adr-0012-histories-and-adr-0014-snapshots",
    provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "ceg-storage-schema-v1")),
    apply_statements=(
        """CREATE TABLE records (
            id_kind TEXT NOT NULL, id_value TEXT NOT NULL,
            v_major INTEGER NOT NULL, v_minor INTEGER NOT NULL, v_patch INTEGER NOT NULL,
            prerelease TEXT, provenance_id TEXT NOT NULL, timestamp TEXT NOT NULL,
            uncertainty TEXT, codec_name TEXT NOT NULL, codec_version INTEGER NOT NULL,
            payload BLOB NOT NULL, content_hash TEXT NOT NULL,
            PRIMARY KEY (id_kind,id_value,v_major,v_minor,v_patch)
        )""",
        """CREATE TABLE events (
            id_kind TEXT NOT NULL, id_value TEXT NOT NULL,
            v_major INTEGER NOT NULL, v_minor INTEGER NOT NULL, v_patch INTEGER NOT NULL,
            prerelease TEXT, provenance_id TEXT NOT NULL, timestamp TEXT NOT NULL,
            uncertainty TEXT, event_kind TEXT NOT NULL,
            codec_name TEXT, codec_version INTEGER, payload BLOB,
            content_hash TEXT NOT NULL,
            PRIMARY KEY (id_kind,id_value,v_major,v_minor,v_patch)
        )""",
        """CREATE TABLE blobs (
            id_kind TEXT NOT NULL, id_value TEXT NOT NULL,
            algorithm TEXT NOT NULL, digest TEXT NOT NULL, size INTEGER NOT NULL,
            provenance_id TEXT NOT NULL, timestamp TEXT NOT NULL,
            content_type TEXT, rights TEXT, uncertainty TEXT, content_hash TEXT NOT NULL,
            PRIMARY KEY (id_kind,id_value)
        )""",
        """CREATE TABLE snapshots (
            id_kind TEXT NOT NULL, id_value TEXT NOT NULL,
            v_major INTEGER NOT NULL, v_minor INTEGER NOT NULL, v_patch INTEGER NOT NULL,
            prerelease TEXT, provenance_id TEXT NOT NULL, timestamp TEXT NOT NULL,
            uncertainty TEXT, digest TEXT NOT NULL, content_hash TEXT NOT NULL,
            PRIMARY KEY (id_kind,id_value,v_major,v_minor,v_patch)
        )""",
        """CREATE TABLE snapshot_records (
            snapshot_kind TEXT NOT NULL, snapshot_id TEXT NOT NULL,
            snapshot_major INTEGER NOT NULL, snapshot_minor INTEGER NOT NULL,
            snapshot_patch INTEGER NOT NULL, ordinal INTEGER NOT NULL,
            member_kind TEXT NOT NULL, member_id TEXT NOT NULL,
            member_major INTEGER NOT NULL, member_minor INTEGER NOT NULL,
            member_patch INTEGER NOT NULL,
            PRIMARY KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch,ordinal),
            FOREIGN KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch)
              REFERENCES snapshots(id_kind,id_value,v_major,v_minor,v_patch),
            FOREIGN KEY (member_kind,member_id,member_major,member_minor,member_patch)
              REFERENCES records(id_kind,id_value,v_major,v_minor,v_patch)
        )""",
        """CREATE TABLE snapshot_events (
            snapshot_kind TEXT NOT NULL, snapshot_id TEXT NOT NULL,
            snapshot_major INTEGER NOT NULL, snapshot_minor INTEGER NOT NULL,
            snapshot_patch INTEGER NOT NULL, ordinal INTEGER NOT NULL,
            member_kind TEXT NOT NULL, member_id TEXT NOT NULL,
            member_major INTEGER NOT NULL, member_minor INTEGER NOT NULL,
            member_patch INTEGER NOT NULL,
            PRIMARY KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch,ordinal),
            FOREIGN KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch)
              REFERENCES snapshots(id_kind,id_value,v_major,v_minor,v_patch),
            FOREIGN KEY (member_kind,member_id,member_major,member_minor,member_patch)
              REFERENCES events(id_kind,id_value,v_major,v_minor,v_patch)
        )""",
        """CREATE TABLE snapshot_blobs (
            snapshot_kind TEXT NOT NULL, snapshot_id TEXT NOT NULL,
            snapshot_major INTEGER NOT NULL, snapshot_minor INTEGER NOT NULL,
            snapshot_patch INTEGER NOT NULL, ordinal INTEGER NOT NULL,
            member_kind TEXT NOT NULL, member_id TEXT NOT NULL,
            PRIMARY KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch,ordinal),
            FOREIGN KEY (snapshot_kind,snapshot_id,snapshot_major,snapshot_minor,snapshot_patch)
              REFERENCES snapshots(id_kind,id_value,v_major,v_minor,v_patch),
            FOREIGN KEY (member_kind,member_id) REFERENCES blobs(id_kind,id_value)
        )""",
        "CREATE INDEX records_latest ON records(id_kind,id_value,v_major DESC,v_minor DESC,v_patch DESC)",
        "CREATE INDEX events_latest ON events(id_kind,id_value,v_major DESC,v_minor DESC,v_patch DESC)",
        "CREATE INDEX snapshots_latest ON snapshots(id_kind,id_value,v_major DESC,v_minor DESC,v_patch DESC)",
    ),
    rollback_statements=(
        "DROP TABLE snapshot_blobs",
        "DROP TABLE snapshot_events",
        "DROP TABLE snapshot_records",
        "DROP TABLE snapshots",
        "DROP TABLE blobs",
        "DROP TABLE events",
        "DROP TABLE records",
    ),
)


class MigrationRunner:
    """Apply or roll back an ordered migration history atomically."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        migrations: tuple[SchemaMigration, ...],
        *,
        actor: str,
    ) -> None:
        self._connection = connection
        self._migrations = tuple(sorted(migrations, key=lambda item: item.version))
        if not isinstance(actor, str) or not actor:
            raise MalformedInputError("migration actor must be non-empty")
        self._actor = actor
        versions = tuple(item.version for item in self._migrations)
        if versions != tuple(range(1, len(versions) + 1)):
            raise MalformedInputError("migration versions must be contiguous from 1")
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            self._connection.execute(
                """CREATE TABLE IF NOT EXISTS _ceg_migrations (
                    version INTEGER PRIMARY KEY, name TEXT NOT NULL,
                    checksum TEXT NOT NULL, provenance_id TEXT NOT NULL,
                    applied_by TEXT NOT NULL, applied_at TEXT NOT NULL
                )"""
            )
            self._connection.execute(
                """CREATE TABLE IF NOT EXISTS _ceg_migration_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL, version INTEGER NOT NULL,
                    name TEXT NOT NULL, checksum TEXT NOT NULL,
                    provenance_id TEXT NOT NULL, actor TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                )"""
            )
            self._connection.commit()
        except Exception:
            self._connection.rollback()
            raise

    @property
    def current_version(self) -> int:
        row = self._connection.execute(
            "SELECT COALESCE(MAX(version), 0) FROM _ceg_migrations"
        ).fetchone()
        return int(row[0])

    def verify(self) -> None:
        known = {item.version: item for item in self._migrations}
        for version, name, checksum, provenance_id in self._connection.execute(
            "SELECT version,name,checksum,provenance_id FROM _ceg_migrations ORDER BY version"
        ):
            migration = known.get(version)
            if (
                migration is None
                or migration.name != name
                or migration.checksum != checksum
                or migration.provenance.record.value != provenance_id
            ):
                raise AdversarialInputError(
                    f"migration history mismatch at schema version {version}"
                )

    def migrate(self, target_version: int | None = None) -> int:
        self.verify()
        target = len(self._migrations) if target_version is None else target_version
        if target < self.current_version:
            raise StaleVersionError("migrate target is older; use rollback explicitly")
        if target > len(self._migrations):
            raise MalformedInputError(f"unknown migration target {target}")
        for migration in self._migrations[self.current_version : target]:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in migration.apply_statements:
                    self._connection.execute(statement)
                self._connection.execute(
                    "INSERT INTO _ceg_migrations VALUES (?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (
                        migration.version,
                        migration.name,
                        migration.checksum,
                        migration.provenance.record.value,
                        self._actor,
                    ),
                )
                self._connection.execute(
                    "INSERT INTO _ceg_migration_events(action,version,name,checksum,provenance_id,actor,occurred_at) VALUES ('apply',?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (
                        migration.version,
                        migration.name,
                        migration.checksum,
                        migration.provenance.record.value,
                        self._actor,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return self.current_version

    def rollback(self, target_version: int) -> int:
        self.verify()
        if (
            isinstance(target_version, bool)
            or not isinstance(target_version, int)
            or target_version < 0
        ):
            raise MalformedInputError("rollback target must be a non-negative integer")
        if target_version > self.current_version:
            raise MalformedInputError("rollback target is newer than current schema")
        for version in range(self.current_version, target_version, -1):
            migration = self._migrations[version - 1]
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in migration.rollback_statements:
                    self._connection.execute(statement)
                self._connection.execute(
                    "DELETE FROM _ceg_migrations WHERE version = ?", (version,)
                )
                self._connection.execute(
                    "INSERT INTO _ceg_migration_events(action,version,name,checksum,provenance_id,actor,occurred_at) VALUES ('rollback',?,?,?,?,?,strftime('%Y-%m-%dT%H:%M:%fZ','now'))",
                    (
                        migration.version,
                        migration.name,
                        migration.checksum,
                        migration.provenance.record.value,
                        self._actor,
                    ),
                )
                self._connection.commit()
            except Exception:
                self._connection.rollback()
                raise
        return self.current_version
