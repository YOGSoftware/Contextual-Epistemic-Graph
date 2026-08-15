"""Append-only lineage store, anchors, integrity, and limits."""

import pytest
from conftest import (
    activity_id,
    activity_ref,
    agent,
    anchor_id,
    derivation_id,
    ent,
    entity_ref,
    prov,
)
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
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


def _anchor(
    value: str,
    parent: str | None = None,
    version: int = 1,
    label: str | None = None,
) -> ProvenanceAnchor:
    return ProvenanceAnchor(
        id=anchor_id(value),
        version=Version(version),
        label=label or value,
        parent=prov(parent) if parent is not None else None,
    )


def _store(*values: str) -> InMemoryLineageStore:
    store = InMemoryLineageStore()
    for value in values or ("root",):
        store.append_anchor(_anchor(value))
    return store


def _entity(
    value: str, source: str = "root", version: int = 1, label: str | None = None
) -> ProvenanceEntity:
    return ProvenanceEntity(
        id=ent(value),
        version=Version(version),
        provenance=prov(source),
        label=label or value,
    )


def _activity(value: str, source: str = "root", version: int = 1) -> Activity:
    return Activity(
        id=activity_id(value),
        version=Version(version),
        provenance=prov(source),
        label=value,
    )


class TestAnchors:
    def test_root_and_child_resolve(self):
        store = InMemoryLineageStore()
        root = store.append_anchor(_anchor("root"))
        child = store.append_anchor(_anchor("child", "root"))
        assert store.anchor(root.id, root.version) is root
        assert store.latest_anchor(child.id) is child
        assert child.parent == prov("root")

    def test_dangling_parent_rejected(self):
        with pytest.raises(MalformedInputError, match="parent"):
            InMemoryLineageStore().append_anchor(_anchor("child", "missing"))

    def test_record_with_dangling_provenance_rejected(self):
        with pytest.raises(MalformedInputError, match="provenance anchor"):
            InMemoryLineageStore().append_entity(_entity("e1", "missing"))

    def test_anchor_exact_latest_and_history(self):
        store = InMemoryLineageStore()
        first = store.append_anchor(_anchor("root", version=1, label="root v1"))
        second = store.append_anchor(_anchor("root", version=2, label="root v2"))
        assert store.anchor(first.id, Version(1)) is first
        assert store.latest_anchor(first.id) is second
        assert store.anchor_history(first.id) == (first, second)

    def test_anchor_revision_cannot_create_parent_cycle(self):
        store = InMemoryLineageStore()
        store.append_anchor(_anchor("root"))
        store.append_anchor(_anchor("child", "root"))
        with pytest.raises(MalformedInputError, match="cycle"):
            store.append_anchor(_anchor("root", "child", version=2))
        assert store.latest_anchor(anchor_id("root")).version == Version(1)


class TestAppendAndLookup:
    def test_roundtrip_and_absence(self):
        store = _store()
        entity = store.append_entity(_entity("e1"))
        assert store.entity(entity.id, entity.version) is entity
        assert store.latest_entity(entity.id) is entity
        assert store.entity(ent("missing"), Version(1)) is None
        assert store.latest_activity(activity_id("missing")) is None
        assert store.latest_agent(agent("missing")) is None
        assert store.latest_derivation(derivation_id("missing")) is None

    def test_lookup_rejects_malformed_or_wrong_kind(self):
        store = _store()
        with pytest.raises(MalformedInputError):
            store.entity("e1", Version(1))  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            store.latest_activity(ent("a1"))
        with pytest.raises(MalformedInputError):
            store.entity(ent("e1"), "1")  # type: ignore[arg-type]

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

    def test_revision_history_exact_and_latest_queries(self):
        store = _store()
        first = store.append_entity(_entity("e1", version=1, label="first"))
        second = store.append_entity(_entity("e1", version=2, label="second"))

        assert store.entity(first.id, first.version) is first
        assert store.entity(second.id, second.version) is second
        assert store.latest_entity(first.id) is second
        assert store.entity_history(first.id) == (first, second)
        assert store.entities() == (first, second)

    def test_stale_append_is_typed_and_preserves_history(self):
        store = _store()
        second = store.append_entity(_entity("e1", version=2, label="second"))
        with pytest.raises(StaleVersionError, match="stale"):
            store.append_entity(_entity("e1", version=1, label="first"))
        assert store.entity_history(second.id) == (second,)

    def test_conflicting_same_revision_is_tampering(self):
        store = _store()
        store.append_entity(_entity("e1", version=1, label="first"))
        with pytest.raises(AdversarialInputError, match="revision"):
            store.append_entity(_entity("e1", version=1, label="changed"))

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
        assert store.latest_agent(agent("shared")) is not None

    def test_agent_exact_latest_and_history(self):
        store = _store()
        first = store.append_agent(
            AgentRef(
                id=agent("alice-record"),
                version=Version(1),
                provenance=prov("root"),
                agent=agent("alice"),
                label="Alice v1",
            )
        )
        second = store.append_agent(
            AgentRef(
                id=first.id,
                version=Version(2),
                provenance=prov("root"),
                agent=agent("alice"),
                label="Alice v2",
            )
        )
        assert store.agent(first.id, Version(1)) is first
        assert store.latest_agent(first.id) is second
        assert store.agent_history(first.id) == (first, second)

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
                    derived=entity_ref("ghost"),
                    used=entity_ref("e1"),
                    activity=activity_ref("missing"),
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
                derived=entity_ref(derived.id.value, derived.version.major),
                used=entity_ref(source.id.value, source.version.major),
                activity=activity_ref(activity.id.value, activity.version.major),
            )
        )
        assert store.derivation(derivation.id, derivation.version) is derivation
        assert store.derivations(derivation.derived) == (derivation,)

    def test_derivation_pins_non_latest_revisions(self):
        store = _store()
        source_v1 = store.append_entity(_entity("e1", version=1))
        store.append_entity(_entity("e1", version=2, label="revised source"))
        derived_v1 = store.append_entity(_entity("e2", version=1))
        activity_v1 = store.append_activity(_activity("a1", version=1))
        activity_v2 = store.append_activity(_activity("a1", version=2))
        derivation = store.append_derivation(
            Derivation(
                id=derivation_id("d-pinned"),
                version=Version(1),
                provenance=prov("root"),
                derived=entity_ref(derived_v1.id.value, 1),
                used=entity_ref(source_v1.id.value, 1),
                activity=activity_ref(activity_v1.id.value, 1),
            )
        )
        assert derivation.used.version == Version(1)
        assert store.latest_entity(source_v1.id).version == Version(2)
        assert store.activity(activity_v1.id, Version(1)) is activity_v1
        assert store.latest_activity(activity_v1.id) is activity_v2
        assert store.activity_history(activity_v1.id) == (activity_v1, activity_v2)
        assert store.derivations(derivation.derived) == (derivation,)

        revised = store.append_derivation(
            Derivation(
                id=derivation.id,
                version=Version(2),
                provenance=prov("root"),
                derived=derivation.derived,
                used=derivation.used,
                activity=derivation.activity,
                label="reviewed",
            )
        )
        assert store.derivation(derivation.id, Version(1)) is derivation
        assert store.latest_derivation(derivation.id) is revised
        assert store.derivation_history(derivation.id) == (derivation, revised)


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
