"""Durability, transaction, authorization, migration, and codec contracts."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pytest
from conftest import NOW, make_blob, make_event, make_record, snapshot_id
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    ProvenanceRef,
    StaleVersionError,
    UnsupportedSemanticsError,
    Version,
)

from storage import (
    AuthorizationError,
    CodecRegistry,
    MigrationAdapter,
    Principal,
    RoleAuthorizationPolicy,
    SQLiteRepositoryAdapter,
    StorageAction,
    TransactionalRepositoryAdapter,
)

ALL_ACTIONS = frozenset(StorageAction)


def policy(**roles: frozenset[StorageAction]) -> RoleAuthorizationPolicy:
    return RoleAuthorizationPolicy(roles)


def open_store(path, actions=ALL_ACTIONS, codecs=None):
    return SQLiteRepositoryAdapter(
        path,
        principal=Principal("test-user", ("role",)),
        authorization=policy(role=actions),
        codecs=codecs,
    )


def test_reopen_preserves_exact_latest_history_provenance_and_snapshot(tmp_path):
    path = tmp_path / "ceg.db"
    with open_store(path) as store:
        v1 = store.append_record(make_record("r", version=1))
        v2 = store.append_record(make_record("r", version=2, payload="v2"))
        event = store.append_event(make_event("e"))
        blob = store.put_blob(make_blob("b"))
        snapshot = store.create_snapshot(
            snapshot_id("s"),
            Version(1),
            ProvenanceRef(Id(IdKind.PROVENANCE, "snapshot-provenance")),
            NOW,
        )

    with open_store(path) as store:
        assert store.record(v1.id, v1.version) == v1
        assert store.latest_record(v1.id) == v2
        assert store.record_history(v1.id) == (v1, v2)
        assert store.event(event.id, event.version) == event
        assert store.blob(blob.id) == blob
        restored = store.snapshot(snapshot.id, snapshot.version)
        assert restored == snapshot
        assert restored is not None
        assert restored.provenance == snapshot.provenance


def test_sqlite_implements_transaction_and_migration_capability_ports(
    tmp_path: Path,
) -> None:
    with open_store(tmp_path / "ceg.db") as store:
        transactional: TransactionalRepositoryAdapter = store
        migratable: MigrationAdapter = store
        assert transactional.records() == ()
        assert migratable.schema_version == 1


def test_snapshot_memberships_pin_exact_revisions(tmp_path):
    with open_store(tmp_path / "ceg.db") as store:
        v1 = store.append_record(make_record("r", version=1))
        snapshot = store.create_snapshot(
            snapshot_id("s"),
            Version(1),
            ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            NOW,
        )
        store.append_record(make_record("r", version=2, payload="new"))
        assert store.snapshot(snapshot.id, snapshot.version).records == (v1,)


def test_transaction_commit_and_rollback_are_atomic(tmp_path):
    with open_store(tmp_path / "ceg.db") as store:
        with pytest.raises(RuntimeError), store.transaction():
            store.append_record(make_record("rolled-back"))
            store.append_event(make_event("rolled-back"))
            raise RuntimeError("abort")
        assert store.records() == ()
        assert store.events() == ()

        with store.transaction():
            store.append_record(make_record("committed"))
            with store.transaction():
                store.append_event(make_event("committed"))
        assert len(store.records()) == 1
        assert len(store.events()) == 1


def test_revision_replay_tamper_and_stale_policy_match_adr_0012(tmp_path):
    with open_store(tmp_path / "ceg.db") as store:
        original = store.append_record(make_record("r", version=1))
        assert store.append_record(make_record("r", version=1)) == original
        with pytest.raises(AdversarialInputError):
            store.append_record(make_record("r", version=1, payload="changed"))
        store.append_record(make_record("r", version=3, payload="new"))
        with pytest.raises(StaleVersionError):
            store.append_record(make_record("r", version=2, payload="stale"))


def test_authorization_is_deny_by_default_per_action(tmp_path):
    path = tmp_path / "ceg.db"
    with open_store(path) as store:
        store.append_record(make_record("r"))

    read_only = frozenset({StorageAction.READ})
    with open_store(path, read_only) as store:
        assert len(store.records()) == 1
        with pytest.raises(AuthorizationError):
            store.append_record(make_record("forbidden"))
        with pytest.raises(AuthorizationError):
            store.rollback_schema(0)

    with pytest.raises(AuthorizationError):
        open_store(tmp_path / "new.db", frozenset())


def test_schema_migration_and_authorized_rollback(tmp_path):
    path = tmp_path / "ceg.db"
    store = open_store(path)
    assert store.schema_version == 1
    store.rollback_schema(0)
    assert store.schema_version == 0
    store.migrate()
    assert store.schema_version == 1
    store.close()
    connection = sqlite3.connect(path)
    assert connection.execute(
        "SELECT action,provenance_id,actor FROM _ceg_migration_events ORDER BY sequence"
    ).fetchall() == [
        ("apply", "ceg-storage-schema-v1", "test-user"),
        ("rollback", "ceg-storage-schema-v1", "test-user"),
        ("apply", "ceg-storage-schema-v1", "test-user"),
    ]
    connection.close()


def test_migration_checksum_tampering_is_detected(tmp_path):
    path = tmp_path / "ceg.db"
    with open_store(path):
        pass
    connection = sqlite3.connect(path)
    connection.execute("UPDATE _ceg_migrations SET checksum='bad' WHERE version=1")
    connection.commit()
    connection.close()
    with pytest.raises(AdversarialInputError):
        open_store(path)


@dataclass(frozen=True)
class PrefixCodec:
    name: str = "test.prefix"
    version: int = 7

    def encode(self, value: object) -> bytes:
        assert isinstance(value, str)
        return ("encoded:" + value).encode()

    def decode(self, payload: bytes) -> object:
        return payload.decode().removeprefix("encoded:")


def test_explicit_codec_roundtrip_and_missing_version_failure(tmp_path):
    path = tmp_path / "ceg.db"
    registry = CodecRegistry(PrefixCodec())
    record = make_record("r", payload="domain")
    with open_store(path, codecs=registry) as store:
        store.append_record(record)
        assert store.record(record.id, record.version) == record

    with open_store(path) as store, pytest.raises(UnsupportedSemanticsError):
        store.record(record.id, record.version)


def test_row_tampering_is_detected_before_data_is_returned(tmp_path):
    path = tmp_path / "ceg.db"
    record = make_record("r")
    with open_store(path) as store:
        store.append_record(record)
    connection = sqlite3.connect(path)
    connection.execute("UPDATE records SET timestamp='2026-08-16T00:00:00+00:00'")
    connection.commit()
    connection.close()
    with open_store(path) as store, pytest.raises(AdversarialInputError):
        store.record(record.id, record.version)
