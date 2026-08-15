"""Behavior and invariants for source-dependence assessment.

Covers normal classification (independent / dependent / underspecified),
deterministic result identity, dependency-boundary and adversarial inputs
(wrong types, duplicate ids, shared provenance, resource limits), and value
invariants of :class:`DependenceAssessment`.
"""

from dataclasses import replace

import pytest
from conftest import (
    activity,
    claim,
    evidence_id,
    link,
    observation,
    prov,
    result,
    source,
)
from core import MalformedInputError, ResourceLimitError, Version

from evidence import (
    DependenceAssessment,
    DependenceRelation,
    Evidence,
    EvidenceActivity,
    Uncertainty,
    assess_dependence,
)


def make_activity(id, provenance, method="ceg.evidence.dependence"):
    return EvidenceActivity(
        id=id,
        version=Version(1, 0, 0),
        provenance=provenance,
        method=method,
    )


def make_evidence(eid, src, copies=None, provenance="ev-p"):
    return Evidence(
        id=eid,
        version=Version(1, 0, 0),
        provenance=prov(provenance),
        observation=observation("o1"),
        observation_version=Version(1),
        claim=claim("c1"),
        link=link(eid, source(src), copies=copies),
        label="evidence item",
    )


def e(id_value):
    return make_evidence(evidence_id(id_value), "s1")


class TestDependenceClassification:
    def test_independent_when_sources_distinct_no_copies(self):
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s2")
        res = assess_dependence((a, b), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.INDEPENDENT
        assert res.dependent == ()
        assert res.sources == ()
        assert res.uncertainty is None

    def test_shared_source_marks_items_dependent(self):
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s1")
        res = assess_dependence((a, b), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.DEPENDENT
        assert set(res.dependent) == {evidence_id("a"), evidence_id("b")}
        assert res.sources == (source("s1"),)

    def test_copy_edge_marks_copier_dependent(self):
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s2", copies=evidence_id("a"))
        res = assess_dependence((a, b), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.DEPENDENT
        assert res.dependent == (evidence_id("b"),)
        # sources are distinct; only the copy edge marks dependence
        assert res.sources == ()

    def test_empty_set_abstains_underspecified(self):
        res = assess_dependence((), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.UNDERSPECIFIED
        assert res.uncertainty is not None
        assert res.uncertainty.reason != ""

    def test_copy_edge_to_outside_set_abstains(self):
        a = make_evidence(evidence_id("a"), "s1", copies=evidence_id("outside"))
        res = assess_dependence((a,), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.UNDERSPECIFIED
        assert res.uncertainty is not None

    def test_unknown_is_a_valid_abstention_not_a_verdict(self):
        # UNDERSPECIFIED never asserts truth; it is a typed abstention.
        res = assess_dependence((), make_activity(activity("a1"), prov("ap")))
        assert res.relation is DependenceRelation.UNDERSPECIFIED
        assert res.relation.value == "underspecified"


class TestDependenceIdentity:
    def test_result_is_deterministic_over_immutable_inputs(self):
        act = make_activity(activity("a1"), prov("ap"))
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s1")
        res1 = assess_dependence((a, b), act)
        res2 = assess_dependence((a, b), act)
        assert res1.id == res2.id

    def test_result_identity_is_order_independent(self):
        act = make_activity(activity("a1"), prov("ap"))
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s1")
        res1 = assess_dependence((a, b), act)
        res2 = assess_dependence((b, a), act)
        assert res1.id == res2.id

    def test_result_identity_binds_activity_and_items(self):
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s1")
        res1 = assess_dependence((a, b), make_activity(activity("a1"), prov("ap")))
        res2 = assess_dependence((a, b), make_activity(activity("a2"), prov("ap2")))
        assert res1.id != res2.id

    def test_result_exposes_item_versions_and_binds_activity_version(self):
        a = make_evidence(evidence_id("a"), "s1")
        first_activity = make_activity(activity("a1"), prov("ap"))
        revised_activity = EvidenceActivity(
            id=first_activity.id,
            version=Version(2),
            provenance=first_activity.provenance,
            method="ceg.evidence.dependence-v2",
        )
        first = assess_dependence((a,), first_activity)
        revised = assess_dependence((a,), revised_activity)
        assert first.item_versions == (a.version,)
        assert first.id != revised.id

    def test_result_identity_binds_item_versions(self):
        a = make_evidence(evidence_id("a"), "s1")
        b = make_evidence(evidence_id("b"), "s1")
        res1 = assess_dependence((a, b), make_activity(activity("a1"), prov("ap")))
        a2 = Evidence(
            id=evidence_id("a"),
            version=Version(2, 0, 0),
            provenance=prov("ev-p"),
            observation=observation("o1"),
            observation_version=Version(1),
            claim=claim("c1"),
            link=link(evidence_id("a"), source("s1")),
            label="evidence item",
        )
        res2 = assess_dependence((a2, b), make_activity(activity("a1"), prov("ap")))
        assert res1.id != res2.id


class TestDependenceFailureAndAdversarial:
    def test_items_must_be_tuple_of_evidence(self):
        act = make_activity(activity("a1"), prov("ap"))
        with pytest.raises(MalformedInputError):
            assess_dependence([e("a")], act)  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            assess_dependence((claim("c1"),), act)  # type: ignore[arg-type]

    def test_activity_must_be_evidence_activity(self):
        with pytest.raises(MalformedInputError):
            assess_dependence((e("a"),), "not-activity")  # type: ignore[arg-type]

    def test_duplicate_evidence_ids_rejected(self):
        act = make_activity(activity("a1"), prov("ap"))
        with pytest.raises(MalformedInputError):
            assess_dependence((e("a"), e("a")), act)

    def test_shared_activity_provenance_rejected(self):
        a = make_evidence(evidence_id("a"), "s1", provenance="ap")  # same ref
        act = make_activity(activity("a1"), prov("ap"))
        with pytest.raises(MalformedInputError):
            assess_dependence((a,), act)

    def test_oversized_set_rejected(self):
        act = make_activity(activity("a1"), prov("ap"))
        # 1024 is allowed; 1025 exceeds the resource limit.
        many = tuple(e(f"e{i}") for i in range(1024))
        assert len(assess_dependence(many, act).items) == 1024
        too_many = tuple(e(f"e{i}") for i in range(1025))
        with pytest.raises(ResourceLimitError):
            assess_dependence(too_many, act)


class TestDependenceAssessmentValueInvariants:
    def test_id_must_be_result_kind(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=claim("c1"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                relation=DependenceRelation.INDEPENDENT,
                activity=activity("a1"),
                method="m",
            )

    def test_items_must_be_evidence_kind(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=result("r1"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(claim("c1"),),
                item_versions=(Version(1, 0, 0),),
                relation=DependenceRelation.INDEPENDENT,
                activity=activity("a1"),
                method="m",
            )

    def test_dependent_must_be_evidence_kind(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=result("r2"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                relation=DependenceRelation.DEPENDENT,
                dependent=(source("s1"),),
                activity=activity("a1"),
                method="m",
            )

    def test_sources_must_be_source_kind(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=result("r3"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                relation=DependenceRelation.DEPENDENT,
                sources=(evidence_id("a"),),
                activity=activity("a1"),
                method="m",
            )

    def test_relation_must_be_dependence_relation(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=result("r4"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                relation="independent",  # type: ignore[arg-type]
                activity=activity("a1"),
                method="m",
            )

    def test_activity_must_be_activity_kind(self):
        with pytest.raises(MalformedInputError):
            DependenceAssessment(
                id=result("r5"),
                version=Version(1, 0, 0),
                provenance=prov("ap"),
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                relation=DependenceRelation.INDEPENDENT,
                activity=claim("c1"),
                method="m",
            )

    def test_method_must_be_nonempty_and_bounded(self):
        base = {
            "id": result("r6"),
            "version": Version(1, 0, 0),
            "provenance": prov("ap"),
            "items": (evidence_id("a"),),
            "item_versions": (Version(1, 0, 0),),
            "relation": DependenceRelation.INDEPENDENT,
            "activity": activity("a1"),
        }
        with pytest.raises(MalformedInputError):
            DependenceAssessment(**base, method="")
        with pytest.raises(ResourceLimitError):
            DependenceAssessment(**base, method="x" * 257)

    def test_oversized_dependent_and_sources_rejected(self):
        base = {
            "id": result("r7"),
            "version": Version(1, 0, 0),
            "provenance": prov("ap"),
            "relation": DependenceRelation.DEPENDENT,
            "activity": activity("a1"),
            "method": "m",
        }
        with pytest.raises(ResourceLimitError):
            DependenceAssessment(
                **base,
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                dependent=tuple(evidence_id(f"d{i}") for i in range(1025)),
            )
        with pytest.raises(ResourceLimitError):
            DependenceAssessment(
                **base,
                items=(evidence_id("a"),),
                item_versions=(Version(1, 0, 0),),
                sources=tuple(source(f"s{i}") for i in range(1025)),
            )

    def test_carries_uncertainty_note(self):
        res = DependenceAssessment(
            id=result("r8"),
            version=Version(1, 0, 0),
            provenance=prov("ap"),
            items=(),
            item_versions=(),
            relation=DependenceRelation.UNDERSPECIFIED,
            activity=activity("a1"),
            method="m",
            uncertainty=Uncertainty("no items"),
        )
        assert res.uncertainty is not None

    def test_relation_details_cannot_contradict(self):
        independent = assess_dependence(
            (e("a"),), make_activity(activity("a1"), prov("ap"))
        )
        with pytest.raises(MalformedInputError, match="requires dependent"):
            replace(independent, relation=DependenceRelation.DEPENDENT)
        with pytest.raises(MalformedInputError, match="subset"):
            replace(
                independent,
                relation=DependenceRelation.DEPENDENT,
                dependent=(evidence_id("outside"),),
            )
