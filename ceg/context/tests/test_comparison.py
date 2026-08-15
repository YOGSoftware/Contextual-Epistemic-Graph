"""Context comparison behavior.

Covers the normal COMPATIBLE/REFINEMENT/CONTEXT_MISMATCH/UNDERSPECIFIED
relations, the EXAMPLES.md context cases, determinism, and the
malformed/adversarial failure boundary of :func:`compare_contexts`.
"""

from dataclasses import replace

import pytest
from conftest import activity_id, ctx, property_record, prov, result_id, term_record
from core import Id, IdKind, MalformedInputError, Version

from context import (
    ComparisonActivity,
    Context,
    ContextRelation,
    Definition,
    Dimension,
    compare_contexts,
)


def _d(key: str, value: str, defn=None) -> Dimension:
    return Dimension(property=property_record(key), value=value, definition=defn)


def _ctx(cid: str, *dims) -> Context:
    return Context(
        id=ctx(cid),
        version=Version(1, 0, 0),
        provenance=prov("p-" + cid),
        dimensions=dims,
    )


def _act(aid: str = "act1", p: str = "p-act1") -> ComparisonActivity:
    return ComparisonActivity(
        id=activity_id(aid),
        method="baseline-equality",
        version=Version(1, 0, 0),
        provenance=prov(p),
    )


class TestCompareBaseline:
    def test_compatible_same_scope(self):
        left = _ctx("c1", _d("place", "A"))
        right = _ctx("c2", _d("place", "A"))
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.COMPATIBLE
        assert r.mismatched == ()
        assert r.refinement is None

    def test_context_mismatch_differing_shared_axis(self):
        # EXAMPLES.md "apparent contradiction": same words, different reference frame.
        left = _ctx(
            "c1",
            _d(
                "frame",
                "geocentric",
                Definition(term_record("frame"), "reference frame"),
            ),
        )
        right = _ctx(
            "c2",
            _d(
                "frame",
                "heliocentric",
                Definition(term_record("frame"), "reference frame"),
            ),
        )
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.CONTEXT_MISMATCH
        assert r.mismatched == (property_record("frame").id,)

    def test_jurisdictional_difference_reported_mismatch(self):
        # EXAMPLES.md "legal jurisdiction": differing jurisdiction is not jointly
        # scoped at the context level; downstream decides compatible claims.
        left = _ctx(
            "c1",
            _d("jurisdiction", "A", Definition(term_record("legal"), "governed by A")),
        )
        right = _ctx(
            "c2",
            _d("jurisdiction", "B", Definition(term_record("legal"), "governed by B")),
        )
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.CONTEXT_MISMATCH
        assert r.mismatched == (property_record("jurisdiction").id,)

    def test_temporal_difference_reported_mismatch(self):
        # EXAMPLES.md "temporal change": differing time is not jointly scoped at
        # the context level; versioned-claim compatibility is downstream.
        left = _ctx(
            "c1", _d("time", "2020", Definition(term_record("time"), "effective date"))
        )
        right = _ctx(
            "c2", _d("time", "2024", Definition(term_record("time"), "effective date"))
        )
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.CONTEXT_MISMATCH
        assert r.mismatched == (property_record("time").id,)

    def test_refinement_narrower_applicability(self):
        # EXAMPLES.md "context refinement": drug works -> subgroup/dose/time claim.
        broad = _ctx("c1", _d("drug", "works"))
        narrow = _ctx(
            "c2",
            _d("drug", "works"),
            _d("population", "adults"),
            _d("dose", "10mg"),
        )
        r = compare_contexts(broad, narrow, _act())
        assert r.relation is ContextRelation.REFINEMENT
        assert r.refinement == narrow.id

        reverse = compare_contexts(narrow, broad, _act("act2"))
        assert reverse.relation is ContextRelation.REFINEMENT
        assert reverse.refinement == narrow.id  # narrower is still the same context

    def test_refinement_direction_names_narrower(self):
        broad = _ctx("c1", _d("drug", "works"))
        narrow = _ctx("c2", _d("drug", "works"), _d("dose", "10mg"))
        r = compare_contexts(broad, narrow, _act())
        assert r.refinement == narrow.id
        r2 = compare_contexts(narrow, broad, _act("act2"))
        assert r2.refinement == narrow.id

    def test_underspecified_missing_definition(self):
        # Differing shared axis with no definition on either side: abstain.
        left = _ctx("c1", _d("scale", "small"))
        right = _ctx("c2", _d("scale", "large"))
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.UNDERSPECIFIED
        assert r.mismatched == (property_record("scale").id,)
        assert r.uncertainty is not None

    def test_underspecified_empty_context(self):
        left = _ctx("c1")
        right = _ctx("c2", _d("place", "A"))
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.UNDERSPECIFIED

    def test_mixed_mismatch_abstains_when_any_axis_underspecified(self):
        # One differing axis has a definition, another differing axis lacks one
        # on both sides: the comparison must abstain (UNDERSPECIFIED), not
        # classify CONTEXT_MISMATCH for the interpretable axis.
        left = _ctx(
            "c1",
            _d("scale", "small"),
            _d(
                "frame",
                "geocentric",
                Definition(term_record("frame"), "reference frame"),
            ),
        )
        right = _ctx(
            "c2",
            _d("scale", "large"),
            _d(
                "frame",
                "heliocentric",
                Definition(term_record("frame"), "reference frame"),
            ),
        )
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.UNDERSPECIFIED
        assert r.mismatched == (
            property_record("scale").id,
            property_record("frame").id,
        )
        assert r.uncertainty is not None

    def test_compatible_ambiguous_overlap(self):
        # Disjoint extra axes, agreement on shared axis: treated as compatible.
        left = _ctx("c1", _d("place", "A"), _d("population", "adults"))
        right = _ctx("c2", _d("place", "A"), _d("jurisdiction", "B"))
        r = compare_contexts(left, right, _act())
        assert r.relation is ContextRelation.COMPATIBLE

    def test_equal_labels_with_distinct_ontology_ids_abstain(self):
        left_property = property_record("place-left", label="place")
        right_property = property_record("place-right", label="place")
        left = _ctx("c1", Dimension(left_property, "A"))
        right = _ctx("c2", Dimension(right_property, "A"))

        result = compare_contexts(left, right, _act())

        assert result.relation is ContextRelation.UNDERSPECIFIED
        assert result.mismatched == (left_property.id, right_property.id)

    def test_different_property_versions_abstain(self):
        left = _ctx(
            "c1",
            Dimension(property_record("place", Version(1)), "A"),
        )
        right = _ctx(
            "c2",
            Dimension(property_record("place", Version(2)), "A"),
        )

        result = compare_contexts(left, right, _act())

        assert result.relation is ContextRelation.UNDERSPECIFIED
        assert result.mismatched == (property_record("place").id,)

    def test_deterministic(self):
        left = _ctx(
            "c1", _d("frame", "g", Definition(term_record("frame"), "reference frame"))
        )
        right = _ctx(
            "c2", _d("frame", "h", Definition(term_record("frame"), "reference frame"))
        )
        a = _act()
        r1 = compare_contexts(left, right, a)
        r2 = compare_contexts(left, right, a)
        assert r1 == r2

    def test_result_identity_from_activity(self):
        left = _ctx("c1", _d("place", "A"))
        right = _ctx("c2", _d("place", "A"))
        r1 = compare_contexts(left, right, _act("act1"))
        r2 = compare_contexts(left, right, _act("act2"))
        assert r1.id != r2.id  # distinct activities -> distinct result identities

    def test_result_identity_binds_activity_version(self):
        left = _ctx("c1", _d("place", "A"))
        right = _ctx("c2", _d("place", "A"))
        first_activity = _act("act1")
        revised_activity = ComparisonActivity(
            id=first_activity.id,
            method="baseline-equality-v2",
            version=Version(2),
            provenance=first_activity.provenance,
        )
        assert (
            compare_contexts(left, right, first_activity).id
            != compare_contexts(left, right, revised_activity).id
        )

    def test_result_identity_distinct_for_different_pairs(self):
        # Same activity comparing different context pairs must not collapse to
        # one result identity (auditability: result binds left and right).
        act = _act("act1")
        r1 = compare_contexts(
            _ctx("c1", _d("place", "A")), _ctx("c2", _d("place", "A")), act
        )
        r2 = compare_contexts(
            _ctx("c3", _d("place", "A")), _ctx("c4", _d("place", "A")), act
        )
        assert r1.id != r2.id
        assert r1.left == ctx("c1") and r1.right == ctx("c2")
        assert r2.left == ctx("c3") and r2.right == ctx("c4")

    def test_result_identity_binds_orientation(self):
        # Comparing (left, right) and (right, left) are distinct results.
        a = _ctx("c1", _d("place", "A"))
        b = _ctx("c2", _d("place", "B", Definition(term_record("place"), "the place")))
        act = _act("act1")
        r_ab = compare_contexts(a, b, act)
        r_ba = compare_contexts(b, a, act)
        assert r_ab.id != r_ba.id

    def test_result_identity_and_envelope_bind_input_versions(self):
        left_v1 = _ctx("c1", _d("place", "A"))
        left_v2 = Context(
            id=left_v1.id,
            version=Version(2),
            provenance=prov("p-c1-v2"),
            dimensions=left_v1.dimensions,
        )
        right = _ctx("c2", _d("place", "A"))
        activity = _act()

        first = compare_contexts(left_v1, right, activity)
        revised = compare_contexts(left_v2, right, activity)

        assert first.id != revised.id
        assert first.left_version == Version(1)
        assert revised.left_version == Version(2)
        assert revised.right_version == right.version

    def test_result_identity_bounded_for_long_ids(self):
        # Long context ids must not overflow the core Id length limit when the
        # result id is derived (DoS guard on the derived identity).
        long = "x" * 500
        a = _ctx("c1", _d("place", "A"))
        b = Context(
            id=Id(IdKind.CONTEXT, long),
            version=Version(1, 0, 0),
            provenance=prov("p-long"),
            dimensions=(_d("place", "A"),),
        )
        act = _act("act1")
        r = compare_contexts(a, b, act)
        assert len(r.id.value) <= 1024
        assert r.id.kind is IdKind.RESULT

    def test_result_preserves_inputs_and_method(self):
        left = _ctx("c1", _d("place", "A"))
        right = _ctx(
            "c2", _d("place", "B", Definition(term_record("place"), "the place"))
        )
        r = compare_contexts(left, right, _act())
        assert r.left == left.id
        assert r.left_version == left.version
        assert r.right == right.id
        assert r.right_version == right.version
        assert r.method == "baseline-equality"
        assert r.version == Version(1, 0, 0)

    def test_result_relation_details_cannot_contradict(self):
        compatible = compare_contexts(
            _ctx("c1", _d("place", "A")),
            _ctx("c2", _d("place", "A")),
            _act(),
        )
        with pytest.raises(MalformedInputError, match="requires refinement"):
            replace(compatible, relation=ContextRelation.REFINEMENT)
        with pytest.raises(MalformedInputError, match="requires mismatched"):
            replace(compatible, relation=ContextRelation.CONTEXT_MISMATCH)


class TestCompareFailure:
    def test_left_must_be_context(self):
        with pytest.raises(MalformedInputError):
            compare_contexts("not-a-context", _ctx("c2"), _act())  # type: ignore[arg-type]

    def test_right_must_be_context(self):
        with pytest.raises(MalformedInputError):
            compare_contexts(_ctx("c1"), "not-a-context", _act())  # type: ignore[arg-type]

    def test_activity_must_be_comparison_activity(self):
        with pytest.raises(MalformedInputError):
            compare_contexts(_ctx("c1"), _ctx("c2"), "act")  # type: ignore[arg-type]

    def test_activity_provenance_distinct_from_contexts(self):
        # Activity shares a context's provenance reference: adversarial/ambiguous audit.
        shared = prov("p-c1")
        left = Context(
            id=ctx("c1"),
            version=Version(1, 0, 0),
            provenance=shared,
            dimensions=(_d("place", "A"),),
        )
        right = _ctx("c2", _d("place", "A"))
        with pytest.raises(MalformedInputError):
            compare_contexts(
                left,
                right,
                ComparisonActivity(
                    id=activity_id("act1"),
                    method="baseline-equality",
                    version=Version(1, 0, 0),
                    provenance=shared,
                ),
            )

    def test_activity_id_kind_must_be_activity(self):
        with pytest.raises(MalformedInputError):
            ComparisonActivity(
                id=Id(IdKind.CLAIM, "act1"),
                method="m",
                version=Version(1),
                provenance=prov("p-act"),
            )

    def test_activity_method_validated(self):
        with pytest.raises(MalformedInputError):
            ComparisonActivity(
                id=activity_id("act1"),
                method="",
                version=Version(1),
                provenance=prov("p-act"),
            )

    def test_compatibility_result_id_kind_required(self):
        # Result id is RESULT-kind; wrong kind is rejected at construction.
        from context import CompatibilityResult

        with pytest.raises(MalformedInputError):
            CompatibilityResult(
                id=Id(IdKind.CLAIM, "r1"),
                left=ctx("c1"),
                left_version=Version(1),
                right=ctx("c2"),
                right_version=Version(1),
                relation=ContextRelation.COMPATIBLE,
                activity=activity_id("act1"),
                method="m",
                version=Version(1),
                provenance=prov("p-r"),
            )

    def test_compatibility_result_mismatched_validated(self):
        from context import CompatibilityResult

        with pytest.raises(MalformedInputError):
            CompatibilityResult(
                id=result_id("r1"),
                left=ctx("c1"),
                left_version=Version(1),
                right=ctx("c2"),
                right_version=Version(1),
                relation=ContextRelation.CONTEXT_MISMATCH,
                mismatched=(Id(IdKind.CLAIM, "bad"),),
                activity=activity_id("act1"),
                method="m",
                version=Version(1),
                provenance=prov("p-r"),
            )

    def test_compatibility_result_refinement_kind_required(self):
        from context import CompatibilityResult

        with pytest.raises(MalformedInputError):
            CompatibilityResult(
                id=result_id("r1"),
                left=ctx("c1"),
                left_version=Version(1),
                right=ctx("c2"),
                right_version=Version(1),
                relation=ContextRelation.REFINEMENT,
                refinement=Id(IdKind.CLAIM, "x"),  # wrong kind
                activity=activity_id("act1"),
                method="m",
                version=Version(1),
                provenance=prov("p-r"),
            )
