"""Cross-module contracts between the ontology and core packages."""

from datetime import datetime, timezone

import pytest
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
)

from ontology import (
    Constraint,
    PropertyValues,
    Shape,
    ValidationActivity,
    ValidationOutcome,
    ValidationSubject,
    validate_shape,
)


def test_ontology_preserves_canonical_core_values_across_validation():
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    shape = Shape(
        id=Id(IdKind.ONTOLOGY_SHAPE, "person-shape"),
        version=Version(1),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "shape-source")),
        label="person",
        constraints=(Constraint(Id(IdKind.ONTOLOGY_PROPERTY, "age"), min_count=1),),
    )
    subject = ValidationSubject(
        id=Id(IdKind.ENTITY, "person-42"),
        version=Version(7),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "data-source")),
        context=Id(IdKind.CONTEXT, "adult-us-2026"),
        context_version=Version(3),
        properties=(PropertyValues(Id(IdKind.ONTOLOGY_PROPERTY, "age"), (42,)),),
    )
    activity = ValidationActivity(
        id=Id(IdKind.ACTIVITY, "validation-42"),
        version=Version(2),
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "validation-event")),
        timestamp=timestamp,
        method="ceg.ontology.shape",
    )

    result = validate_shape(shape, subject, activity)

    assert type(result.id) is Id
    assert result.subject is subject.id
    assert result.subject_version is subject.version
    assert result.context is subject.context
    assert result.context_version is subject.context_version
    assert result.version is activity.version
    assert result.provenance is activity.provenance
    assert result.timestamp is timestamp
    assert result.outcome is ValidationOutcome.PASS


def test_core_errors_cross_the_ontology_boundary_unchanged():
    with pytest.raises(MissingProvenanceError):
        ValidationActivity(
            id=Id(IdKind.ENTITY, "activity"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            method="shape",
        )
    with pytest.raises(MalformedInputError):
        Constraint(Id(IdKind.ONTOLOGY_PROPERTY, "age"), min_count=2, max_count=1)
