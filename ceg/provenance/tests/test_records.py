"""Value-type invariants for provenance records.

Covers normal construction, malformed/adversarial input, missing provenance,
resource limits, and the semantic-category checks on Id kinds.
"""

from datetime import datetime, timezone

import pytest
from conftest import activity_id, agent, derivation_id, ent, entity_ref, prov
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from provenance import (
    Activity,
    ActivityRevisionRef,
    AgentRef,
    Derivation,
    EntityRevisionRef,
    ProvenanceEntity,
    ProvenanceRecord,
    Uncertainty,
)


def _ts() -> datetime:
    return datetime(2026, 1, 1, tzinfo=timezone.utc)


class TestProvenanceEntity:
    def test_valid_entity(self):
        e = ProvenanceEntity(
            id=ent("e1"),
            version=Version(1),
            provenance=prov(),
            label="e1-label",
            timestamp=_ts(),
        )
        assert e.label == "e1-label"
        assert isinstance(e, ProvenanceRecord)
        assert e.provenance == prov()

    def test_id_kind_must_be_entity(self):
        with pytest.raises(MalformedInputError):
            ProvenanceEntity(
                id=Id(IdKind.CLAIM, "e1"),
                version=Version(1),
                provenance=prov(),
                label="claim-as-entity",
            )

    def test_label_must_be_nonempty_str(self):
        with pytest.raises(MalformedInputError):
            ProvenanceEntity(
                id=ent("e1"),
                version=Version(1),
                provenance=prov(),
                label="",
            )
        with pytest.raises(MalformedInputError):
            ProvenanceEntity(
                id=ent("e1"),
                version=Version(1),
                provenance=prov(),
                label=42,  # type: ignore[arg-type]
            )

    def test_label_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            ProvenanceEntity(
                id=ent("e1"),
                version=Version(1),
                provenance=prov(),
                label="x" * 10_000,
            )

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            ProvenanceEntity(
                id=ent("e1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                label="e",
            )


class TestActivity:
    def test_valid_activity(self):
        a = Activity(
            id=activity_id("a1"), version=Version(1), provenance=prov(), label="gen"
        )
        assert a.label == "gen"

    def test_id_kind_must_be_activity(self):
        with pytest.raises(MalformedInputError):
            Activity(
                id=Id(IdKind.SOURCE, "a1"),
                version=Version(1),
                provenance=prov(),
                label="gen",
            )

    def test_label_must_be_nonempty(self):
        with pytest.raises(MalformedInputError):
            Activity(
                id=activity_id("a1"), version=Version(1), provenance=prov(), label=""
            )

    def test_label_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Activity(
                id=activity_id("a1"),
                version=Version(1),
                provenance=prov(),
                label="x" * 10_000,
            )


class TestAgentRef:
    def test_valid_agent_ref(self):
        r = AgentRef(
            id=agent("r1"), version=Version(1), provenance=prov(), agent=agent("alice")
        )
        assert r.agent == agent("alice")

    def test_agent_kind_must_be_agent(self):
        with pytest.raises(MalformedInputError):
            AgentRef(
                id=agent("r1"),
                version=Version(1),
                provenance=prov(),
                agent=ent("alice"),
            )

    def test_optional_label(self):
        r = AgentRef(
            id=agent("r1"), version=Version(1), provenance=prov(), agent=agent("alice")
        )
        assert r.label is None
        r2 = AgentRef(
            id=agent("r1"),
            version=Version(1),
            provenance=prov(),
            agent=agent("alice"),
            label="alice",
        )
        assert r2.label == "alice"

    def test_label_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            AgentRef(
                id=agent("r1"),
                version=Version(1),
                provenance=prov(),
                agent=agent("alice"),
                label="x" * 10_000,
            )


class TestDerivation:
    def test_revision_refs_validate_kinds_and_versions(self):
        with pytest.raises(MalformedInputError):
            EntityRevisionRef(Id(IdKind.MODEL, "m1"), Version(1))
        with pytest.raises(MalformedInputError):
            ActivityRevisionRef(activity_id("a1"), "1")  # type: ignore[arg-type]

    def test_valid_derivation(self):
        d = Derivation(
            id=derivation_id("d1"),
            version=Version(1),
            provenance=prov(),
            derived=entity_ref("e2"),
            used=entity_ref("e1"),
        )
        assert d.derived == entity_ref("e2")
        assert d.used == entity_ref("e1")
        assert d.activity is None

    def test_derived_used_must_be_entity_kind(self):
        for field in ("derived", "used"):
            with pytest.raises(MalformedInputError):
                kwargs = {"derived": entity_ref("e2"), "used": entity_ref("e1")}
                kwargs[field] = Id(IdKind.CLAIM, "x")
                Derivation(
                    id=derivation_id("d1"),
                    version=Version(1),
                    provenance=prov(),
                    **kwargs,  # type: ignore[arg-type]
                )

    def test_activity_must_be_activity_kind(self):
        with pytest.raises(MalformedInputError):
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=prov(),
                derived=entity_ref("e2"),
                used=entity_ref("e1"),
                activity=Id(IdKind.MODEL, "a1"),  # type: ignore[arg-type]
            )

    def test_self_derivation_rejected(self):
        with pytest.raises(MalformedInputError):
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=prov(),
                derived=entity_ref("e1"),
                used=entity_ref("e1"),
            )

    def test_distinct_revisions_of_one_stable_entity_may_be_related(self):
        derivation = Derivation(
            id=derivation_id("revision-lineage"),
            version=Version(1),
            provenance=prov(),
            derived=entity_ref("e1", 2),
            used=entity_ref("e1", 1),
        )
        assert derivation.derived.id == derivation.used.id
        assert derivation.derived.version != derivation.used.version

    def test_derivation_requires_provenance(self):
        with pytest.raises(MissingProvenanceError):
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                derived=entity_ref("e2"),
                used=entity_ref("e1"),
            )

    def test_label_optional_nonempty(self):
        with pytest.raises(MalformedInputError):
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=prov(),
                derived=entity_ref("e2"),
                used=entity_ref("e1"),
                label="",
            )

    def test_label_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Derivation(
                id=derivation_id("d1"),
                version=Version(1),
                provenance=prov(),
                derived=entity_ref("e2"),
                used=entity_ref("e1"),
                label="x" * 10_000,
            )


class TestUncertainty:
    def test_valid_uncertainty(self):
        u = Uncertainty("the source is disputed")
        assert u.reason == "the source is disputed"
        assert str(u) == "uncertain: the source is disputed"

    def test_reason_must_be_nonempty_str(self):
        with pytest.raises(MalformedInputError):
            Uncertainty(reason="")
        with pytest.raises(MalformedInputError):
            Uncertainty(reason=42)  # type: ignore[arg-type]

    def test_reason_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Uncertainty(reason="x" * 10_000)

    def test_uncertainty_carried_on_record(self):
        u = Uncertainty("derivation edge is provisional")
        e = ProvenanceEntity(
            id=ent("e1"),
            version=Version(1),
            provenance=prov(),
            label="e1",
            uncertainty=u,
        )
        assert e.uncertainty is u

    def test_record_rejects_non_uncertainty_note(self):
        with pytest.raises(MalformedInputError):
            ProvenanceEntity(
                id=ent("e1"),
                version=Version(1),
                provenance=prov(),
                label="e1",
                uncertainty="not an uncertainty",  # type: ignore[arg-type]
            )
