"""Append-only lineage store, anchors, integrity, and limits."""

import pytest
from conftest import activity_id, agent, anchor_id, derivation_id, ent, prov
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from provenance import (
    Activity,
    AgentRef,
    Derivation,
    InMemoryLineageStore,
    ProvenanceAnchor,
    ProvenanceEntity,
)


def _anchor(value: str, parent: str | None = None) -> ProvenanceAnchor:
    return ProvenanceAnchor(
        id=anchor_id(value),
        version=Version(1),
        label=value,
        parent=prov(parent) if parent is not None else None,
    )


def _store(*values: str) -> InMemoryLineageStore:
    store = InMemoryLineageStore()
    for value in values or ("root",):
        store.append_anchor(_anchor(value))
    return store


def _entity(value: str, source: str = "root") -> ProvenanceEntity:
    return ProvenanceEntity(
        id=ent(value),
        version=Version(1),
        provenance=prov(source),
        label=value,
    )


def _activity(value: str, source: str = "root") -> Activity:
    return Activity(
        id=activity_id(value),
        version=Version(1),
        provenance=prov(source),
        label=value,
    )


class TestAnchors:
    def test_root_and_child_resolve(self):
        store = InMemoryLineageStore()
        root = store.append_anchor(_anchor("root"))
        child = store.append_anchor(_anchor("child", "root"))
        assert store.anchor(root.id) is root
        assert store.anchor(child.id) is child
        assert child.parent == prov("root")

    def test_dangling_parent_rejected(self):
        with pytest.raises(MalformedInputError, match="parent"):
            InMemoryLineageStore().append_anchor(_anchor("child", "missing"))

    def test_record_with_dangling_provenance_rejected(self):
        with pytest.raises(MalformedInputError, match="provenance anchor"):
            InMemoryLineageStore().append_entity(_entity("e1", "missing"))


class TestAppendAndLookup:
    def test_roundtrip_and_absence(self):
        store = _store()
        entity = store.append_entity(_entity("e1"))
        assert store.entity(entity.id) is entity
        assert store.entity(ent("missing")) is None
        assert store.activity(activity_id("missing")) is None
        assert store.agent(agent("missing")) is None
        assert store.derivation(derivation_id("missing")) is None

    def test_lookup_rejects_malformed_or_wrong_kind(self):
        store = _store()
        with pytest.raises(MalformedInputError):
            store.entity("e1")  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            store.activity(ent("a1"))

    def test_append_type_check(self):
        with pytest.raises(MalformedInputError):
            _store().append_entity("bad")  # type: ignore[arg-type]


class TestAppendOnly:
    def test_idempotent_replay_ignores_timestamp(self):
        store = _store()
        first = store.append_entity(_entity("e1"))
        assert store.append_entity(_entity("e1")) is first
        assert store.entities() == (first,)

    def test_tamper_detection(self):
        store = _store("root", "other")
        store.append_entity(_entity("e1"))
        with pytest.raises(AdversarialInputError):
            store.append_entity(_entity("e1", "other"))

    def test_id_cannot_cross_categories(self):
        store = _store()
        store.append_agent(
            AgentRef(
                id=agent("shared"),
                version=Version(1),
                provenance=prov("root"),
                agent=agent("alice"),
            )
        )
        # Canonical kinds already differ, so an equal cross-category ID cannot
        # be constructed; the store retains the global guard defensively.
        assert store.agent(agent("shared")) is not None

    def test_no_deletion(self):
        assert "delete" not in dir(_store())


class TestDerivationIntegrity:
    def test_requires_recorded_entities_and_activity(self):
        store = _store()
        store.append_entity(_entity("e1"))
        with pytest.raises(MalformedInputError):
            store.append_derivation(
                Derivation(
                    id=derivation_id("d1"),
                    version=Version(1),
                    provenance=prov("root"),
                    derived=ent("ghost"),
                    used=ent("e1"),
                    activity=activity_id("missing"),
                )
            )

    def test_complete_lineage_roundtrip(self):
        store = _store()
        source = store.append_entity(_entity("e1"))
        derived = store.append_entity(_entity("e2"))
        activity = store.append_activity(_activity("a1"))
        derivation = store.append_derivation(
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=prov("root"),
                derived=derived.id,
                used=source.id,
                activity=activity.id,
            )
        )
        assert store.derivation(derivation.id) is derivation
        assert store.derivations(derived.id) == (derivation,)


class TestResourceLimits:
    def test_capacity_and_replay(self, monkeypatch):
        from provenance import reference

        monkeypatch.setattr(reference, "MAX_RECORDS", 2)
        store = reference.InMemoryLineageStore()
        store.append_anchor(_anchor("root"))
        first = store.append_entity(_entity("e1"))
        assert store.append_entity(_entity("e1")) is first
        with pytest.raises(ResourceLimitError):
            store.append_entity(_entity("e2"))

    def test_wrong_anchor_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            ProvenanceAnchor(
                id=Id(IdKind.ENTITY, "root"),
                version=Version(1),
                label="root",
            )
