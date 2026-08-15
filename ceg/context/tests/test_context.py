"""Context value-type invariants.

Covers normal construction, provenance/version requirements, Id-kind checks,
unique dimension keys, dimension cardinality bounds, and label validation.
"""

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest
from conftest import ctx, property_record, prov
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from context import Context, ContextObject, Dimension, Uncertainty

MAX_DIMENSIONS = 1_024
MAX_LABEL_LENGTH = 1_024


def _dim(key: str, value: str) -> Dimension:
    return Dimension(property=property_record(key), value=value)


class TestContext:
    def test_valid_context(self):
        c = Context(
            id=ctx("c1"),
            version=Version(1, 0, 0),
            provenance=prov(),
            dimensions=(_dim("place", "A"),),
            label="context-c1",
            timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        assert c.label == "context-c1"
        assert isinstance(c, ContextObject)
        assert c.dimensions[0].property_id == property_record("place").id

    def test_id_kind_must_be_context(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=Id(IdKind.CLAIM, "c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(),
            )

    def test_missing_provenance(self):
        with pytest.raises(MissingProvenanceError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                dimensions=(),
            )

    def test_version_must_be_version(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version="1.0",  # type: ignore[arg-type]
                provenance=prov(),
                dimensions=(),
            )

    def test_dimensions_must_be_tuple_of_dimension(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions="place",  # type: ignore[arg-type]
            )
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(_dim("place", "A"), "not-a-dimension"),  # type: ignore[list-item]
            )

    def test_duplicate_dimension_keys_rejected(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(_dim("place", "A"), _dim("place", "B")),
            )

    def test_dimension_cardinality_bound(self):
        dims = tuple(_dim(f"axis{i}", "v") for i in range(MAX_DIMENSIONS + 1))
        with pytest.raises(ResourceLimitError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=dims,
            )

    def test_label_validation(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(),
                label="",
            )
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(),
                label=42,  # type: ignore[arg-type]
            )
        with pytest.raises(ResourceLimitError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(),
                label="x" * (MAX_LABEL_LENGTH + 1),
            )

    def test_uncertainty_is_optional_and_typed(self):
        c = Context(
            id=ctx("c1"),
            version=Version(1),
            provenance=prov(),
            dimensions=(),
            uncertainty=Uncertainty("partly unresolved"),
        )
        assert c.uncertainty is not None
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(),
                uncertainty="note",  # type: ignore[arg-type]
            )

    def test_immutability(self):
        c = Context(
            id=ctx("c1"),
            version=Version(1),
            provenance=prov(),
            dimensions=(),
        )
        with pytest.raises(FrozenInstanceError):
            c.label = "other"  # type: ignore[misc]
