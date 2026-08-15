"""Behavior and audit-boundary tests for declared approximation assessment."""

import pytest
from conftest import activity, context_record, model_record, prov
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from models import (
    Approximation,
    ApproximationActivity,
    ApproximationRelation,
    ApproximationResult,
    Model,
    Uncertainty,
    ValidityDomain,
    assess_approximation,
)


def test_declared_approximation_carries_domain_context_and_audit_envelope():
    broad = model_record("relativity")
    context = context_record()
    domain = ValidityDomain("low speed, weak field", context=context)
    narrow = model_record(
        "newtonian",
        approximations=(
            Approximation(
                broader=broad.id,
                broader_version=broad.version,
                validity=domain,
            ),
        ),
    )
    act = activity()

    result = assess_approximation(narrow, broad, act)

    assert result.relation is ApproximationRelation.APPROXIMATES
    assert result.validity == (domain,)
    assert result.validity[0].context is context
    assert result.activity == act.id
    assert result.provenance == act.provenance
    assert result.timestamp == act.timestamp
    assert result.narrow_version == narrow.version
    assert result.broad_version == broad.version
    assert result.id.kind is IdKind.RESULT


def test_no_matching_declaration_is_unrelated():
    broad = model_record("relativity")
    other = Id(IdKind.MODEL, "other")
    narrow = model_record(
        approximations=(Approximation(broader=other, broader_version=Version(1)),),
    )

    result = assess_approximation(narrow, broad, activity())

    assert result.relation is ApproximationRelation.UNRELATED
    assert result.validity == ()
    assert result.uncertainty is None


def test_absent_declaration_abstains_without_guessing_truth():
    result = assess_approximation(
        model_record("narrow"), model_record("broad"), activity()
    )

    assert result.relation is ApproximationRelation.UNDERSPECIFIED
    assert result.uncertainty == Uncertainty(
        "narrow model declares no approximation relationship"
    )


def test_unscoped_declaration_is_explicitly_uncertain():
    broad = model_record("broad")
    narrow = model_record(
        "narrow",
        approximations=(
            Approximation(broader=broad.id, broader_version=broad.version),
        ),
    )

    result = assess_approximation(narrow, broad, activity())

    assert result.relation is ApproximationRelation.APPROXIMATES
    assert result.validity == ()
    assert result.uncertainty == Uncertainty(
        "an approximation declaration has no stated validity domain"
    )


def test_declaration_for_different_broader_revision_abstains():
    broad = model_record("broad", version=Version(2))
    narrow = model_record(
        "narrow",
        approximations=(Approximation(broader=broad.id, broader_version=Version(1)),),
    )

    result = assess_approximation(narrow, broad, activity())

    assert result.relation is ApproximationRelation.UNDERSPECIFIED
    assert result.uncertainty == Uncertainty(
        "approximation declaration targets a different broader-model version"
    )


def test_result_identity_is_deterministic_and_binds_versions_and_orientation():
    act = activity()
    narrow = model_record("narrow")
    broad = model_record("broad")

    first = assess_approximation(narrow, broad, act)
    second = assess_approximation(narrow, broad, act)
    revised = assess_approximation(
        model_record("narrow", version=Version(2)), broad, act
    )
    revised_activity = ApproximationActivity(
        id=act.id,
        version=Version(2),
        provenance=act.provenance,
        method="declared-approximation-v2",
    )
    revised_method = assess_approximation(narrow, broad, revised_activity)
    reversed_result = assess_approximation(broad, narrow, act)

    assert first.id == second.id
    assert first.id != revised.id
    assert first.id != revised_method.id
    assert first.id != reversed_result.id


def test_result_id_is_bounded_for_long_input_ids():
    def minimal(value: str) -> Model:
        return Model(
            id=Id(IdKind.MODEL, value),
            version=Version(1),
            provenance=prov(value[:32]),
            assumptions=(),
            parameters=(),
            predictions=(),
        )

    result = assess_approximation(
        minimal("n" * 1_000),
        minimal("b" * 1_000),
        activity("a" * 1_000),
    )
    assert len(result.id.value) <= 1_024


def test_assessment_requires_distinct_activity_provenance():
    narrow = model_record("narrow")
    broad = model_record("broad")
    act = ApproximationActivity(
        id=Id(IdKind.ACTIVITY, "assessment"),
        version=Version(1),
        provenance=narrow.provenance,
        method="method",
    )
    with pytest.raises(MalformedInputError, match="distinct"):
        assess_approximation(narrow, broad, act)


@pytest.mark.parametrize("position", ["narrow", "broad", "activity"])
def test_assessment_rejects_wrong_argument_types(position):
    values = {
        "narrow": model_record("narrow"),
        "broad": model_record("broad"),
        "activity": activity(),
    }
    values[position] = object()
    with pytest.raises(MalformedInputError):
        assess_approximation(**values)


def test_activity_and_result_validate_canonical_ids_and_method_bounds():
    with pytest.raises(MalformedInputError, match="ACTIVITY-kind"):
        ApproximationActivity(
            id=Id(IdKind.MODEL, "bad"),
            version=Version(1),
            provenance=prov("activity"),
            method="method",
        )
    with pytest.raises(ResourceLimitError):
        ApproximationActivity(
            id=Id(IdKind.ACTIVITY, "bad"),
            version=Version(1),
            provenance=prov("activity"),
            method="x" * 257,
        )
    with pytest.raises(MalformedInputError, match="RESULT-kind"):
        ApproximationResult(
            id=Id(IdKind.MODEL, "bad"),
            version=Version(1),
            provenance=prov("result"),
            narrow=Id(IdKind.MODEL, "n"),
            narrow_version=Version(1),
            broad=Id(IdKind.MODEL, "b"),
            broad_version=Version(1),
            relation=ApproximationRelation.UNRELATED,
            activity=Id(IdKind.ACTIVITY, "a"),
            method="method",
        )


def test_result_rejects_validity_on_non_approximation_relation():
    with pytest.raises(MalformedInputError, match="only valid for APPROXIMATES"):
        ApproximationResult(
            id=Id(IdKind.RESULT, "bad-validity"),
            version=Version(1),
            provenance=prov("result"),
            narrow=Id(IdKind.MODEL, "n"),
            narrow_version=Version(1),
            broad=Id(IdKind.MODEL, "b"),
            broad_version=Version(1),
            relation=ApproximationRelation.UNRELATED,
            validity=(ValidityDomain("scope", context=context_record()),),
            activity=Id(IdKind.ACTIVITY, "a"),
            method="method",
        )
