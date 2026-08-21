"""Tests for shapes and the auditable ontology validation boundary."""

from dataclasses import replace
from datetime import datetime, timezone

import pytest
from conftest import activity_id, ent, property_id, prov, shape_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)

from ontology import (
    Constraint,
    ConstraintViolation,
    PropertyValues,
    Shape,
    ShapeStatus,
    ValidationActivity,
    ValidationOutcome,
    ValidationResult,
    ValidationSubject,
    ViolationCode,
    validate_shape,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
HAS_AGE = property_id("has_age")
HAS_NAME = property_id("has_name")
CONTEXT = Id(IdKind.CONTEXT, "adult-us-2026")
CONTEXT_VERSION = Version(4)


def make_shape(constraints=(), label="person", **kw):
    base = {
        "id": shape_id("s1"),
        "version": Version(1),
        "provenance": prov("shape-prov"),
        "timestamp": NOW,
        "label": label,
        "constraints": constraints,
    }
    base.update(kw)
    return Shape(**base)


def make_subject(subject_id="subject-1", properties=(), context=CONTEXT, **kw):
    base = {
        "id": ent(subject_id),
        "version": Version(3, 2),
        "provenance": prov(f"{subject_id}-prov"),
        "timestamp": NOW,
        "context": context,
        "context_version": CONTEXT_VERSION if context is not None else None,
        "properties": properties,
    }
    base.update(kw)
    return ValidationSubject(**base)


def make_activity(activity_value="activity-1", **kw):
    base = {
        "id": activity_id(activity_value),
        "version": Version(2, 1),
        "provenance": prov(f"{activity_value}-prov"),
        "timestamp": NOW,
        "method": "ceg.ontology.shape",
    }
    base.update(kw)
    return ValidationActivity(**base)


def validate(shape, properties=(), **kw):
    return validate_shape(
        shape, make_subject(properties=properties), make_activity(**kw)
    )


class TestConstraintAndShape:
    def test_underspecified_constraint_rejected(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE)

    def test_property_must_be_id(self):
        with pytest.raises(MalformedInputError):
            Constraint(property="has_age", min_count=1)  # type: ignore[arg-type]

    def test_bool_and_negative_counts_rejected(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=True)  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=-1)

    def test_min_count_cannot_exceed_max_count(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=2, max_count=1)

    def test_unsupported_datatype_is_typed_failure(self):
        with pytest.raises(UnsupportedSemanticsError):
            Constraint(property=HAS_AGE, datatype="anyURI")

    def test_shape_is_immutable_and_bounded(self):
        shape = make_shape((Constraint(property=HAS_AGE, min_count=1),))
        assert shape.status is ShapeStatus.PROPOSED
        with pytest.raises(ResourceLimitError):
            make_shape(
                tuple(
                    Constraint(property=property_id(f"p-{index}"), min_count=1)
                    for index in range(10_001)
                )
            )
        with pytest.raises(ResourceLimitError):
            make_shape(label="x" * 1_025)
        with pytest.raises(ResourceLimitError):
            make_shape(definition="x" * 1_025)


class TestValidationInputs:
    def test_subject_preserves_identity_version_context_and_provenance(self):
        subject = make_subject(
            properties=(PropertyValues(HAS_AGE, (25,)),),
        )
        assert subject.id == ent("subject-1")
        assert subject.version == Version(3, 2)
        assert subject.context == CONTEXT
        assert subject.context_version == CONTEXT_VERSION
        assert subject.provenance == prov("subject-1-prov")
        assert subject.values_for(HAS_AGE) == (25,)

    def test_wrong_kind_property_cannot_collide_by_raw_value(self):
        with pytest.raises(MalformedInputError):
            PropertyValues(Id(IdKind.CLAIM, HAS_AGE.value), (1,))

    def test_duplicate_canonical_property_rejected(self):
        with pytest.raises(MalformedInputError, match="duplicate"):
            make_subject(
                properties=(
                    PropertyValues(HAS_AGE, (1,)),
                    PropertyValues(HAS_AGE, (2,)),
                )
            )

    def test_property_values_are_typed_and_bounded(self):
        with pytest.raises(MalformedInputError):
            PropertyValues(HAS_AGE, [1])  # type: ignore[arg-type]
        with pytest.raises(ResourceLimitError):
            PropertyValues(HAS_AGE, tuple(range(10_001)))

    def test_missing_activity_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            make_activity(provenance=None)


class TestValidateShape:
    def test_pass_and_full_audit_envelope(self):
        shape = make_shape(
            (Constraint(property=HAS_AGE, min_count=1, datatype="integer"),)
        )
        subject = make_subject(properties=(PropertyValues(HAS_AGE, (25,)),))
        activity = make_activity()
        result = validate_shape(shape, subject, activity)

        assert result.outcome is ValidationOutcome.PASS
        assert result.passed
        assert result.shape == shape.id
        assert result.shape_version == shape.version
        assert result.subject == subject.id
        assert result.subject_version == subject.version
        assert result.context == subject.context
        assert result.context_version == subject.context_version
        assert result.activity == activity.id
        assert result.method == activity.method
        assert result.version == activity.version
        assert result.provenance == activity.provenance
        assert result.timestamp == activity.timestamp
        assert result.provenance != shape.provenance

    def test_context_identity_and_version_must_be_paired(self):
        with pytest.raises(MalformedInputError, match="context_version"):
            make_subject(context=CONTEXT, context_version=None)
        with pytest.raises(MalformedInputError, match="requires a context"):
            make_subject(context=None, context_version=Version(1))

    def test_result_cannot_drift_from_subject_context_revision(self):
        result = validate(
            make_shape((Constraint(property=HAS_AGE, min_count=1),)),
            (PropertyValues(HAS_AGE, (25,)),),
        )
        with pytest.raises(MalformedInputError, match="context_version"):
            replace(result, context_version=None)

    def test_structured_min_count_violation(self):
        shape = make_shape((Constraint(property=HAS_AGE, min_count=1),))
        result = validate(shape)
        assert result.outcome is ValidationOutcome.FAIL
        assert result.violations == (
            ConstraintViolation(
                property=HAS_AGE,
                constraint_index=0,
                code=ViolationCode.MIN_COUNT,
                message="expected at least 1, got 0",
            ),
        )

    def test_result_outcome_and_violations_cannot_contradict(self):
        passed = validate(
            make_shape((Constraint(property=HAS_AGE, min_count=1),)),
            (PropertyValues(HAS_AGE, (25,)),),
        )
        with pytest.raises(MalformedInputError, match="requires violations"):
            replace(passed, outcome=ValidationOutcome.FAIL)
        violation = ConstraintViolation(
            property=HAS_AGE,
            constraint_index=0,
            code=ViolationCode.MIN_COUNT,
            message="missing",
        )
        with pytest.raises(MalformedInputError, match="require a FAIL"):
            replace(passed, violations=(violation,))

    def test_structured_max_count_and_datatype_violations(self):
        shape = make_shape(
            (
                Constraint(property=HAS_NAME, max_count=1),
                Constraint(property=HAS_AGE, datatype="integer"),
            )
        )
        result = validate(
            shape,
            (
                PropertyValues(HAS_NAME, ("a", "b")),
                PropertyValues(HAS_AGE, (True,)),
            ),
        )
        assert [item.code for item in result.violations] == [
            ViolationCode.MAX_COUNT,
            ViolationCode.DATATYPE,
        ]
        assert [item.property for item in result.violations] == [HAS_NAME, HAS_AGE]

    def test_unknown_is_a_provenance_bearing_result(self):
        result = validate(make_shape())
        assert isinstance(result, ValidationResult)
        assert result.outcome is ValidationOutcome.UNKNOWN
        assert result.uncertainty is not None
        assert not result.passed

    def test_different_subjects_with_same_outcome_have_distinct_activities(self):
        shape = make_shape((Constraint(property=HAS_AGE, min_count=1),))
        first = validate_shape(
            shape,
            make_subject("first", (PropertyValues(HAS_AGE, (1,)),)),
            make_activity("validate-first"),
        )
        second = validate_shape(
            shape,
            make_subject("second", (PropertyValues(HAS_AGE, (2,)),)),
            make_activity("validate-second"),
        )
        assert first.outcome is second.outcome is ValidationOutcome.PASS
        assert first.id != second.id
        assert first.activity != second.activity

    def test_same_immutable_request_is_idempotent(self):
        shape = make_shape((Constraint(property=HAS_AGE, min_count=1),))
        subject = make_subject(properties=(PropertyValues(HAS_AGE, (1,)),))
        activity = make_activity()
        assert validate_shape(shape, subject, activity) == validate_shape(
            shape, subject, activity
        )

    def test_shape_and_activity_provenance_must_be_distinct(self):
        shape = make_shape()
        activity = make_activity(provenance=shape.provenance)
        with pytest.raises(MalformedInputError, match="distinct"):
            validate_shape(shape, make_subject(), activity)

    def test_subject_and_activity_provenance_must_be_distinct(self):
        subject = make_subject()
        activity = make_activity(provenance=subject.provenance)
        with pytest.raises(MalformedInputError, match="distinct"):
            validate_shape(make_shape(), subject, activity)

    def test_result_identity_binds_all_input_and_activity_versions(self):
        shape = make_shape()
        subject = make_subject()
        activity = make_activity()
        baseline = validate_shape(shape, subject, activity)
        revised_shape = validate_shape(
            make_shape(version=Version(2)), subject, activity
        )
        revised_subject = validate_shape(
            shape, make_subject(version=Version(4)), activity
        )
        revised_activity = validate_shape(
            shape, subject, make_activity(version=Version(3))
        )
        assert (
            len(
                {
                    baseline.id,
                    revised_shape.id,
                    revised_subject.id,
                    revised_activity.id,
                }
            )
            == 4
        )

    def test_subject_context_requires_canonical_context_id(self):
        with pytest.raises(MalformedInputError, match="CONTEXT-kind"):
            make_subject(context=Id(IdKind.CLAIM, "not-context"))

    def test_structured_violation_requires_canonical_property_id(self):
        with pytest.raises(MalformedInputError, match="ONTOLOGY_PROPERTY-kind"):
            ConstraintViolation(
                property=Id(IdKind.CLAIM, "not-property"),
                constraint_index=0,
                code=ViolationCode.MIN_COUNT,
                message="invalid",
            )

    @pytest.mark.parametrize("bad", [None, {}, []])
    def test_raw_mappings_and_bad_subjects_are_rejected(self, bad):
        with pytest.raises(MalformedInputError):
            validate_shape(make_shape(), bad, make_activity())

    def test_non_activity_rejected(self):
        with pytest.raises(MalformedInputError):
            validate_shape(make_shape(), make_subject(), {})
