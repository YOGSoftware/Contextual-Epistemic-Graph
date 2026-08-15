"""Derivation lineage semantics: the wasDerivedFrom edge.

Verifies canonical derivation/activity identities and the audit envelope.
"""

from datetime import datetime, timezone

import pytest
from conftest import activity_id, anchor_id, derivation_id, ent, prov
from core import MalformedInputError, Version

from provenance import (
    Derivation,
    InMemoryLineageStore,
    ProvenanceAnchor,
    ProvenanceEntity,
)


def _ts() -> datetime:
    return datetime(2026, 1, 1, tzinfo=timezone.utc)


def _entity(value: str, prov_value: str) -> ProvenanceEntity:
    return ProvenanceEntity(
        id=ent(value),
        version=Version(1),
        provenance=prov(prov_value),
        label=value,
    )


def _store(*anchors: str) -> InMemoryLineageStore:
    store = InMemoryLineageStore()
    for value in anchors:
        store.append_anchor(ProvenanceAnchor(anchor_id(value), Version(1), label=value))
    return store


def test_derivation_links_distinct_entities_and_activity():
    d = Derivation(
        id=derivation_id("d1"),
        version=Version(2),
        provenance=prov("d-src"),
        derived=ent("e2"),
        used=ent("e1"),
        activity=activity_id("a1"),
        label="transformed e1 into e2",
        timestamp=_ts(),
    )
    assert d.derived == ent("e2")
    assert d.used == ent("e1")
    assert d.activity == activity_id("a1")
    assert d.version == Version(2)
    assert d.provenance == prov("d-src")
    assert d.timestamp == _ts()


def test_derivation_activity_is_optional():
    d = Derivation(
        id=derivation_id("d1"),
        version=Version(1),
        provenance=prov(),
        derived=ent("e2"),
        used=ent("e1"),
    )
    assert d.activity is None


def test_store_preserves_derivation_lineage():
    store = _store("s1", "s2", "d-src")
    store.append_entity(_entity("e1", "s1"))
    store.append_entity(_entity("e2", "s2"))
    d = Derivation(
        id=derivation_id("d1"),
        version=Version(1),
        provenance=prov("d-src"),
        derived=ent("e2"),
        used=ent("e1"),
    )
    store.append_derivation(d)

    assert store.derivation(derivation_id("d1")) is d
    lineage = store.derivations(ent("e2"))
    assert lineage == (d,)
    # e1 was used, not derived; forward lineage of e1 is empty (abstention).
    assert store.derivations(ent("e1")) == ()


def test_derivation_through_activity_requires_recorded_activity():
    store = _store("s1", "s2", "p1")
    store.append_entity(_entity("e1", "s1"))
    store.append_entity(_entity("e2", "s2"))
    d = Derivation(
        id=derivation_id("d1"),
        version=Version(1),
        provenance=prov(),
        derived=ent("e2"),
        used=ent("e1"),
        activity=activity_id("a1"),
    )
    # Activity is not recorded yet; the store must reject (no forward refs).
    with pytest.raises(MalformedInputError):
        store.append_derivation(d)
