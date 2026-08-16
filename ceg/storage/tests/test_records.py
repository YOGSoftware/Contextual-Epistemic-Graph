"""Construction invariants for storage value types.

Covers normal construction, missing/invalid provenance, malformed ids/versions,
resource limits on external text, hex digest validation, size validation, and
uncertainty typing. "Unknown is valid": uncertainty None is allowed and is not
a certainty claim.
"""

import pytest
from conftest import NOW, make_blob, make_record, snapshot_id, source
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from storage import BlobRef, Event, Record, Snapshot, Uncertainty


def test_record_roundtrip_fields(provenance):
    rec = Record(
        id=Id(IdKind.ENTITY, "claim-1"),
        version=Version(2, 1, 0),
        provenance=provenance,
        timestamp=NOW,
        payload="the payload",
        uncertainty=Uncertainty("open question"),
    )
    assert rec.id.kind is IdKind.ENTITY
    assert rec.version == Version(2, 1, 0)
    assert rec.provenance is provenance
    assert rec.timestamp is NOW
    assert rec.payload == "the payload"
    assert rec.uncertainty == Uncertainty("open question")


def test_record_requires_provenance():
    with pytest.raises(MissingProvenanceError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            timestamp=NOW,
            payload="p",
        )


def test_record_rejects_non_provenance():
    with pytest.raises(MalformedInputError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance="not-a-ref",  # type: ignore[arg-type]
            timestamp=NOW,
            payload="p",
        )


def test_record_rejects_malformed_id_and_version():
    with pytest.raises(MalformedInputError):
        Record(
            id="not-an-id",  # type: ignore[arg-type]
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            payload="p",
        )
    with pytest.raises(MalformedInputError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version="1.0",  # type: ignore[arg-type]
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            payload="p",
        )


def test_record_rejects_none_payload():
    with pytest.raises(MalformedInputError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            payload=None,  # type: ignore[arg-type]
        )


def test_record_and_event_reject_mutable_payloads():
    with pytest.raises(MalformedInputError, match="immutable"):
        make_record("x", payload={"mutable": True})
    with pytest.raises(MalformedInputError, match="immutable"):
        Event(
            id=Id(IdKind.EVENT, "e1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            kind="append",
            payload=["mutable"],
        )


def test_record_envelope_must_match_identified_versioned_payload():
    identified = Snapshot(
        id=snapshot_id("payload"),
        version=Version(2),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
        timestamp=NOW,
        records=(),
        events=(),
        blobs=(),
        digest=Snapshot.compute_digest((), (), ()),
    )
    with pytest.raises(MalformedInputError, match="id"):
        Record(
            id=Id(IdKind.SNAPSHOT, "other"),
            version=identified.version,
            provenance=identified.provenance,
            timestamp=NOW,
            payload=identified,
        )
    with pytest.raises(MalformedInputError, match="version"):
        Record(
            id=identified.id,
            version=Version(3),
            provenance=identified.provenance,
            timestamp=NOW,
            payload=identified,
        )


def test_record_rejects_bad_timestamp():
    with pytest.raises(MalformedInputError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp="not-a-time",  # type: ignore[arg-type]
            payload="p",
        )
    with pytest.raises(MalformedInputError, match="UTC"):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW.replace(tzinfo=None),
            payload="p",
        )


def test_record_rejects_bad_uncertainty():
    with pytest.raises(MalformedInputError):
        Record(
            id=Id(IdKind.ENTITY, "x"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            payload="p",
            uncertainty="uncertain",  # type: ignore[arg-type]
        )


def test_event_requires_provenance_and_kind():
    with pytest.raises(MissingProvenanceError):
        Event(
            id=Id(IdKind.EVENT, "e1"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            timestamp=NOW,
            kind="append",
        )
    with pytest.raises(MalformedInputError):
        Event(
            id=Id(IdKind.EVENT, "e1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            kind="",
        )
    with pytest.raises(MalformedInputError):
        Event(
            id=Id(IdKind.EVENT, "e1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            kind=42,  # type: ignore[arg-type]
        )


def test_event_kind_resource_limit():
    with pytest.raises(ResourceLimitError):
        Event(
            id=Id(IdKind.EVENT, "e1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            kind="x" * 1025,
        )


def test_event_optional_payload_and_uncertainty(uncertainty):
    ev = Event(
        id=Id(IdKind.EVENT, "e1"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
        timestamp=NOW,
        kind="append",
        payload=(("n", 1),),
        uncertainty=uncertainty,
    )
    assert ev.payload == (("n", 1),)
    assert ev.uncertainty is uncertainty


def test_blob_requires_hex_digest():
    with pytest.raises(MalformedInputError):
        make_blob("a", digest="nothex")
    with pytest.raises(MalformedInputError):
        make_blob("a", digest="")
    with pytest.raises(MalformedInputError):
        make_blob("a", digest="xyz")

    # Uppercase hex is accepted.
    assert make_blob("a", digest="AB" * 32).digest == "AB" * 32


def test_blob_digest_resource_limit():
    with pytest.raises(ResourceLimitError):
        make_blob("a", digest="ab" * 65)


def test_blob_algorithm_and_size_validation():
    with pytest.raises(MalformedInputError):
        make_blob("a", algorithm="")
    with pytest.raises(MalformedInputError):
        make_blob("a", size=-1)
    with pytest.raises(MalformedInputError):
        make_blob("a", size=True)  # bool is not a valid size


def test_blob_optional_metadata_and_uncertainty(uncertainty):
    blob = BlobRef(
        id=source("a"),
        algorithm="sha256",
        digest="ab" * 32,
        size=10,
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
        timestamp=NOW,
        content_type="text/plain",
        rights="cc-by-4.0",
        uncertainty=uncertainty,
    )
    assert blob.content_type == "text/plain"
    assert blob.rights == "cc-by-4.0"
    assert blob.uncertainty is uncertainty


def test_blob_metadata_resource_limit():
    with pytest.raises(ResourceLimitError):
        BlobRef(
            id=source("a"),
            algorithm="sha256",
            digest="ab" * 32,
            size=10,
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            content_type="x" * 1025,
        )


def test_snapshot_construction(provenance, uncertainty):
    rec = make_record("r")
    digest = Snapshot.compute_digest((rec,), (), ())
    snap = Snapshot(
        id=snapshot_id("s1"),
        version=Version(1),
        provenance=provenance,
        timestamp=NOW,
        records=(rec,),
        events=(),
        blobs=(),
        digest=digest,
        uncertainty=uncertainty,
    )
    assert snap.records == (rec,)
    assert snap.events == ()
    assert snap.blobs == ()
    assert snap.digest == digest
    assert snap.uncertainty is uncertainty


def test_snapshot_requires_provenance_and_digest():
    with pytest.raises(MissingProvenanceError):
        Snapshot(
            id=snapshot_id("s1"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            timestamp=NOW,
            records=(),
            events=(),
            blobs=(),
            digest="ab" * 32,
        )
    with pytest.raises(MalformedInputError):
        Snapshot(
            id=snapshot_id("s1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            records=(),
            events=(),
            blobs=(),
            digest="",
        )


def test_snapshot_rejects_well_formed_but_incorrect_digest():
    with pytest.raises(MalformedInputError, match="does not match"):
        Snapshot(
            id=snapshot_id("s1"),
            version=Version(1),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p")),
            timestamp=NOW,
            records=(),
            events=(),
            blobs=(),
            digest="ab" * 32,
        )


def test_uncertainty_validation():
    with pytest.raises(MalformedInputError):
        Uncertainty("")
    assert Uncertainty("ok").reason == "ok"
    with pytest.raises(ResourceLimitError):
        Uncertainty("x" * 1025)
    assert str(Uncertainty("open")) == "uncertain: open"
