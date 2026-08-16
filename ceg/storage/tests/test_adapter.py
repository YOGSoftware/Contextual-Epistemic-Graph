"""Behavior of the InMemoryRepositoryAdapter reference implementation.

Covers normal append/query behavior, the immutable append/version invariants
(idempotent replay, tamper detection, stale rejection, no overwrite/delete),
blob content immutability, snapshot reproducibility, absent-lookup abstention,
malformed query inputs, and resource limits.
"""

import pytest
from conftest import NOW, make_blob, make_event, make_record, snapshot_id
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from storage import BlobRef, Event, InMemoryRepositoryAdapter
from storage.reference import MAX_RECORDS


@pytest.fixture
def store() -> InMemoryRepositoryAdapter:
    return InMemoryRepositoryAdapter()


def test_append_and_query_roundtrip(store):
    rec = make_record("r1")
    stored = store.append_record(rec)
    assert stored is rec
    assert store.record(rec.id, rec.version) is rec
    assert store.latest_record(rec.id) is rec
    assert store.record_history(rec.id) == (rec,)
    assert store.records() == (rec,)


def test_version_history_under_one_stable_id(store):
    v1 = store.append_record(make_record("r", version=1))
    v2 = store.append_record(make_record("r", version=2))
    assert store.record(v1.id, Version(1)) is v1
    assert store.latest_record(v1.id) is v2
    assert store.record_history(v1.id) == (v1, v2)


def test_idempotent_replay_returns_existing(store):
    rec = make_record("r1")
    store.append_record(rec)
    replayed = store.append_record(make_record("r1", payload="payload"))
    assert replayed is rec
    assert store.records() == (rec,)


def test_conflicting_same_revision_is_tampering(store):
    store.append_record(make_record("r1"))
    with pytest.raises(AdversarialInputError):
        store.append_record(make_record("r1", payload="different"))


def test_stale_append_is_rejected_without_mutation(store):
    v1 = store.append_record(make_record("r", version=1))
    store.append_record(make_record("r", version=3))
    # version 2 is absent from history but below the latest (3): stale, not a replay
    with pytest.raises(StaleVersionError):
        store.append_record(make_record("r", version=2))
    # history is unchanged by the failed append
    assert store.record_history(v1.id) == (v1, store.latest_record(v1.id))


def test_version_gaps_are_allowed(store):
    v1 = store.append_record(make_record("r", version=1))
    v3 = store.append_record(make_record("r", version=3))
    assert store.record(v1.id, Version(3)) is v3
    assert store.record_history(v1.id) == (v1, v3)


def test_absent_lookups_abstain_not_error(store):
    assert store.record(Id(IdKind.ENTITY, "missing"), Version(1)) is None
    assert store.latest_record(Id(IdKind.ENTITY, "missing")) is None
    assert store.record_history(Id(IdKind.ENTITY, "missing")) == ()
    assert store.events() == ()
    assert store.snapshots() == ()
    assert store.blobs() == ()
    assert store.snapshot(Id(IdKind.SNAPSHOT, "s"), Version(1)) is None


def test_lookup_kind_and_type_validation(store):
    with pytest.raises(MalformedInputError):
        store.event(Id(IdKind.ENTITY, "e"), Version(1))  # wrong kind
    with pytest.raises(MalformedInputError):
        store.event("not-id", Version(1))  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        store.event(Id(IdKind.EVENT, "e"), "1.0")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        store.blob(Id(IdKind.ENTITY, "b"))  # wrong kind
    with pytest.raises(MalformedInputError):
        store.snapshot(Id(IdKind.ENTITY, "s"), Version(1))  # wrong kind
    with pytest.raises(MalformedInputError):
        store.record(Id(IdKind.ENTITY, "x"), "1")  # type: ignore[arg-type]


def test_event_requires_event_kind(store):
    with pytest.raises(MalformedInputError):
        Event(
            id=Id(IdKind.ENTITY, "e1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            kind="append",
        )


def test_event_append_and_history(store):
    ev = store.append_event(make_event("e1"))
    assert store.event(ev.id, Version(1)) is ev
    assert store.latest_event(ev.id) is ev
    assert store.event_history(ev.id) == (ev,)
    assert store.events() == (ev,)


def test_event_idempotent_and_tamper(store):
    store.append_event(make_event("e1"))
    assert store.append_event(make_event("e1")) is store.event(
        Id(IdKind.EVENT, "e1"), Version(1)
    )
    with pytest.raises(AdversarialInputError):
        store.append_event(make_event("e1", kind="different"))


def test_blob_content_immutability(store):
    blob = store.put_blob(make_blob("b1"))
    assert store.blob(blob.id) is blob
    # re-putting equal content is idempotent
    assert store.put_blob(make_blob("b1")) is blob
    # different content under the same id is tampering
    with pytest.raises(AdversarialInputError):
        store.put_blob(make_blob("b1", digest="cd" * 32))
    changed_metadata = BlobRef(
        id=blob.id,
        algorithm=blob.algorithm,
        digest=blob.digest,
        size=blob.size,
        provenance=blob.provenance,
        timestamp=NOW,
        rights="different-rights",
    )
    with pytest.raises(AdversarialInputError):
        store.put_blob(changed_metadata)
    assert store.blob(blob.id) is blob


def test_blob_kind_validation(store):
    with pytest.raises(MalformedInputError):
        BlobRef(
            id=Id(IdKind.ENTITY, "b1"),
            algorithm="sha256",
            digest="ab" * 32,
            size=10,
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
        )


def test_snapshot_is_reproducible_and_derived(store):
    store.append_record(make_record("r1"))
    store.append_event(make_event("e1"))
    store.put_blob(make_blob("b1"))

    s1 = store.create_snapshot(
        id=snapshot_id("snap"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
        timestamp=NOW,
    )
    # re-snapshotting an unchanged store is idempotent and digest-stable
    s1b = store.create_snapshot(
        id=snapshot_id("snap"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
        timestamp=NOW,
    )
    assert s1b is s1
    assert s1.digest == s1b.digest
    assert s1.records == (make_record("r1"),)
    assert s1.events == (make_event("e1"),)
    assert s1.blobs == (make_blob("b1"),)
    assert store.snapshot(s1.id, Version(1)) is s1
    assert store.latest_snapshot(s1.id) is s1
    assert store.snapshot_history(s1.id) == (s1,)

    # a different store state yields a different digest
    store.append_record(make_record("r2"))
    s2 = store.create_snapshot(
        id=snapshot_id("snap2"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
        timestamp=NOW,
    )
    assert s2.digest != s1.digest


def test_snapshot_newer_version_extends_history(store):
    s1 = store.create_snapshot(
        id=snapshot_id("snap"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
        timestamp=NOW,
    )
    store.append_record(make_record("r2"))
    s2 = store.create_snapshot(
        id=snapshot_id("snap"),
        version=Version(2),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
        timestamp=NOW,
    )
    assert store.snapshot_history(s1.id) == (s1, s2)
    assert s2.digest != s1.digest


def test_snapshot_kind_and_provenance_validation(store):
    with pytest.raises(MalformedInputError):
        store.create_snapshot(
            id=Id(IdKind.ENTITY, "snap"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
            timestamp=NOW,
        )
    with pytest.raises(MalformedInputError):
        store.create_snapshot(
            id=snapshot_id("snap"),
            version="1",  # type: ignore[arg-type]
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "snap")),
            timestamp=NOW,
        )


def test_capacity_raises_resource_limit():
    store = InMemoryRepositoryAdapter()
    # Override the bound for the test without touching production constants.
    store._count = MAX_RECORDS - 1
    store.append_record(make_record("r1"))
    with pytest.raises(ResourceLimitError):
        store.append_record(make_record("r2"))


def test_provenance_is_retained(store):
    rec = store.append_record(make_record("r1"))
    ev = store.append_event(make_event("e1"))
    blob = store.put_blob(make_blob("b1"))
    assert rec.provenance == make_record("r1").provenance
    assert ev.provenance == make_event("e1").provenance
    assert blob.provenance == make_blob("b1").provenance
