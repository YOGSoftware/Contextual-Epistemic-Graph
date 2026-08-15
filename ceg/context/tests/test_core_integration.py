"""Cross-module contract with core.

Context consumes the canonical core types (Id, Version, ProvenanceRef, typed
failures), preserves them on its envelope and comparison results, and propagates
core typed failures across the package boundary unchanged.
"""

import pytest
from conftest import activity_id, ctx, property_record, prov, term_record
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
)

from context import (
    ComparisonActivity,
    Context,
    ContextRelation,
    Definition,
    Dimension,
    compare_contexts,
)


class TestCoreIntegration:
    def test_context_uses_canonical_core_types(self):
        c = Context(
            id=Id(IdKind.CONTEXT, "c1"),
            version=Version(1, 2, 3),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p1")),
            dimensions=(Dimension(property=property_record("place"), value="A"),),
        )
        assert c.id.kind is IdKind.CONTEXT
        assert isinstance(c.version, Version)
        assert isinstance(c.provenance, ProvenanceRef)
        assert c.version == Version(1, 2, 3)

    def test_missing_provenance_is_core_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                dimensions=(),
            )

    def test_malformed_input_is_core_typed_failure(self):
        with pytest.raises(MalformedInputError):
            Context(
                id=ctx("c1"),
                version=Version(1),
                provenance=prov(),
                dimensions=(Dimension(property="", value="A"),),  # type: ignore[arg-type]
            )

    def test_compare_contexts_preserves_envelope_and_inputs(self):
        left = Context(
            id=ctx("c1"),
            version=Version(1),
            provenance=prov("p1"),
            dimensions=(
                Dimension(
                    property=property_record("place"),
                    value="A",
                    definition=Definition(term=term_record("place"), text="the place"),
                ),
            ),
        )
        right = Context(
            id=ctx("c2"),
            version=Version(1),
            provenance=prov("p2"),
            dimensions=(
                Dimension(
                    property=property_record("place"),
                    value="B",
                    definition=Definition(term=term_record("place"), text="the place"),
                ),
            ),
        )
        act = ComparisonActivity(
            id=activity_id("act1"),
            method="baseline-equality",
            version=Version(1),
            provenance=prov("p-act"),
        )
        r = compare_contexts(left, right, act)
        assert isinstance(r.version, Version)
        assert isinstance(r.provenance, ProvenanceRef)
        assert r.provenance == act.provenance
        assert r.left == left.id
        assert r.left_version == left.version
        assert r.right == right.id
        assert r.right_version == right.version
        assert r.relation is ContextRelation.CONTEXT_MISMATCH
