"""Contracts spanning core, ontology, provenance, and context."""

from datetime import datetime, timezone

from context import ComparisonActivity, Context, Definition, Dimension, compare_contexts
from core import Id, IdKind, ProvenanceRef, Version
from ontology import (
    Constraint,
    Property,
    PropertyValues,
    Shape,
    Term,
    ValidationActivity,
    ValidationOutcome,
    ValidationSubject,
    validate_shape,
)
from provenance import (
    Activity,
    InMemoryLineageStore,
    ProvenanceAnchor,
    ProvenanceEntity,
)

NOW = datetime(2026, 8, 15, tzinfo=timezone.utc)


def provenance_ref(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def anchor(value: str, parent: str | None = None) -> ProvenanceAnchor:
    return ProvenanceAnchor(
        id=Id(IdKind.PROVENANCE, value),
        version=Version(1),
        label=value,
        parent=provenance_ref(parent) if parent else None,
        timestamp=NOW,
    )


def vocabulary_property(value: str) -> Property:
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, value),
        version=Version(2),
        provenance=provenance_ref("vocabulary"),
        timestamp=NOW,
        label=value,
    )


def test_context_and_resolvable_lineage_survive_validation_boundary():
    lineage = InMemoryLineageStore()
    lineage.append_anchor(anchor("root"))
    for value in (
        "vocabulary",
        "context-source",
        "person-source",
        "shape-source",
        "validation-event",
    ):
        lineage.append_anchor(anchor(value, "root"))

    jurisdiction = vocabulary_property("jurisdiction")
    context = Context(
        id=Id(IdKind.CONTEXT, "adult-us-2026"),
        version=Version(4),
        provenance=provenance_ref("context-source"),
        timestamp=NOW,
        dimensions=(Dimension(jurisdiction, "US"),),
    )
    age = vocabulary_property("age")
    subject = ValidationSubject(
        id=Id(IdKind.ENTITY, "person-42"),
        version=Version(3),
        provenance=provenance_ref("person-source"),
        timestamp=NOW,
        context=context.id,
        properties=(PropertyValues(age.id, (42,)),),
    )
    shape = Shape(
        id=Id(IdKind.ONTOLOGY_SHAPE, "adult-shape"),
        version=Version(2),
        provenance=provenance_ref("shape-source"),
        timestamp=NOW,
        label="adult",
        constraints=(Constraint(age.id, min_count=1, datatype="integer"),),
    )
    activity = ValidationActivity(
        id=Id(IdKind.ACTIVITY, "validate-person-42"),
        version=Version(5),
        provenance=provenance_ref("validation-event"),
        timestamp=NOW,
        method="ceg.ontology.shape",
    )

    stored_subject = lineage.append_entity(
        ProvenanceEntity(
            id=subject.id,
            version=subject.version,
            provenance=subject.provenance,
            timestamp=subject.timestamp,
            label="validation subject",
        )
    )
    stored_activity = lineage.append_activity(
        Activity(
            id=activity.id,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            label=activity.method,
        )
    )

    result = validate_shape(shape, subject, activity)

    assert result.id.kind is IdKind.RESULT
    assert result.outcome is ValidationOutcome.PASS
    assert result.subject == stored_subject.id
    assert result.activity == stored_activity.id
    assert result.context == context.id
    assert result.subject_version == subject.version
    assert lineage.anchor(result.provenance.record) is not None


def test_context_uses_ontology_identity_and_provenance_activity_identity():
    place = vocabulary_property("place")
    place_term = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "place"),
        version=Version(2),
        provenance=provenance_ref("vocabulary"),
        label="place",
    )
    definition = Definition(place_term, "geographic applicability")
    left = Context(
        id=Id(IdKind.CONTEXT, "left"),
        version=Version(1),
        provenance=provenance_ref("left-context"),
        dimensions=(Dimension(place, "A", definition),),
    )
    right = Context(
        id=Id(IdKind.CONTEXT, "right"),
        version=Version(1),
        provenance=provenance_ref("right-context"),
        dimensions=(Dimension(place, "B", definition),),
    )
    activity = ComparisonActivity(
        id=Id(IdKind.ACTIVITY, "compare-contexts"),
        version=Version(1),
        provenance=provenance_ref("comparison-event"),
        method="ceg.context.equal",
    )

    result = compare_contexts(left, right, activity)

    assert result.id.kind is IdKind.RESULT
    assert result.activity.kind is IdKind.ACTIVITY
    assert result.mismatched == (place.id,)
    assert result.left_version == left.version
    assert result.right_version == right.version
