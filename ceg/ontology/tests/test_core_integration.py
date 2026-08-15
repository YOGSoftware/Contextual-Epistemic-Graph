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

from ontology import Constraint, Shape, ValidationOutcome, validate_shape


def test_ontology_uses_canonical_core_types_and_preserves_envelope():
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    version = Version(2, 1, 0)
    provenance = ProvenanceRef(Id(IdKind.PROVENANCE, "shape-source"))
    shape = Shape(
        id=Id(IdKind.ENTITY, "person-shape"),
        version=version,
        provenance=provenance,
        timestamp=timestamp,
        label="person",
        constraints=(
            Constraint(
                property=Id(IdKind.ENTITY, "age"),
                min_count=1,
                datatype="integer",
            ),
        ),
    )

    result = validate_shape(shape, {"age": (42,)})

    assert type(result.id) is Id
    assert type(result.version) is Version
    assert type(result.provenance) is ProvenanceRef
    assert result.shape is shape.id
    assert result.version is version
    assert result.provenance is provenance
    assert result.timestamp is timestamp
    assert result.outcome is ValidationOutcome.PASS


def test_core_errors_cross_the_ontology_boundary_unchanged():
    with pytest.raises(MissingProvenanceError):
        Shape(
            id=Id(IdKind.ENTITY, "person-shape"),
            version=Version(1),
            provenance=None,  # type: ignore[arg-type]
            label="person",
        )

    with pytest.raises(MalformedInputError):
        Constraint(property=Id(IdKind.ENTITY, "age"), min_count=2, max_count=1)
