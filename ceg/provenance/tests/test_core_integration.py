"""Cross-module contracts between the provenance and core packages."""

from datetime import datetime, timezone

import pytest
from conftest import anchor_id, derivation_id, ent, entity_ref, prov
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
)

from provenance import (
    Derivation,
    InMemoryLineageStore,
    ProvenanceAnchor,
    ProvenanceEntity,
)


def test_provenance_preserves_canonical_core_values_across_store():
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    entity = ProvenanceEntity(
        id=Id(IdKind.ENTITY, "e1"),
        version=Version(7),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "source")),
        label="e1",
        timestamp=timestamp,
    )
    store = InMemoryLineageStore()
    store.append_anchor(
        ProvenanceAnchor(id=anchor_id("source"), version=Version(1), label="source")
    )
    stored = store.append_entity(entity)

    assert type(stored.id) is Id
    assert stored.id.kind is IdKind.ENTITY
    assert stored.version == Version(7)
    assert stored.provenance == ProvenanceRef(Id(IdKind.PROVENANCE, "source"))
    assert stored.timestamp is timestamp


def test_core_errors_cross_the_provenance_boundary_unchanged():
    with pytest.raises(MissingProvenanceError):
        ProvenanceEntity(
            id=ent("e1"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            label="e1",
        )
    with pytest.raises(MalformedInputError):
        Derivation(
            id=derivation_id("d1"),
            version=Version(1),
            provenance=prov(),
            derived=entity_ref("e2"),
            used=entity_ref("e2"),  # self-derivation is malformed
        )


def test_provenance_uses_canonical_core_types_not_duplicates():
    # The store round-trips the exact canonical core value objects.
    store = InMemoryLineageStore()
    store.append_anchor(
        ProvenanceAnchor(id=anchor_id("p1"), version=Version(1), label="p1")
    )
    e = store.append_entity(
        ProvenanceEntity(
            id=ent("e1"), version=Version(1), provenance=prov(), label="e1"
        )
    )
    assert store.entity(ent("e1"), Version(1)) is e
    assert type(e.id) is Id
    assert isinstance(e.version, Version)
    assert isinstance(e.provenance, ProvenanceRef)
