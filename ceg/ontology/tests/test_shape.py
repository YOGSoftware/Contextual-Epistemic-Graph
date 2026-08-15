"""Tests for Shape and semantic-constraint validation (SHACL-flavoured)."""

import pytest
from conftest import ent, prov
from core import MalformedInputError, UnsupportedSemanticsError, Version

from ontology import (
    Constraint,
    Shape,
    ShapeStatus,
    ValidationOutcome,
    ValidationResult,
    validate_shape,
)


def make_shape(constraints=(), label="person", **kw):
    base = {
        "id": ent("s1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "label": label,
        "constraints": constraints,
    }
    base.update(kw)
    return Shape(**base)


HAS_AGE = ent("has_age")  # property id; values key is its value str
HAS_NAME = ent("has_name")


class TestConstraint:
    def test_underspecified_constraint_rejected(self):
        # None of min_count/max_count/datatype set -> malformed, not accepted.
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE)

    def test_property_must_be_id(self):
        with pytest.raises(MalformedInputError):
            Constraint(property="has_age", min_count=1)  # type: ignore[arg-type]

    def test_bool_count_rejected_as_adversarial(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=True)  # type: ignore[arg-type]

    def test_negative_count_rejected(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=-1)

    def test_unsupported_datatype_is_unsupported_semantics(self):
        with pytest.raises(UnsupportedSemanticsError):
            Constraint(property=HAS_AGE, datatype="anyURI")

    def test_valid_constraint(self):
        c = Constraint(property=HAS_AGE, min_count=1, datatype="integer")
        assert c.property == HAS_AGE
        assert c.min_count == 1
        assert c.datatype == "integer"

    def test_min_count_cannot_exceed_max_count(self):
        with pytest.raises(MalformedInputError):
            Constraint(property=HAS_AGE, min_count=2, max_count=1)


class TestShape:
    def test_valid_shape(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, min_count=1),))
        assert s.label == "person"
        assert s.status is ShapeStatus.PROPOSED
        assert len(s.constraints) == 1

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_shape(label="")

    def test_non_tuple_constraints_rejected(self):
        with pytest.raises(MalformedInputError):
            make_shape(constraints=[Constraint(property=HAS_AGE, min_count=1)])  # type: ignore[arg-type]

    def test_non_constraint_element_rejected(self):
        with pytest.raises(MalformedInputError):
            make_shape(constraints=("nope",))  # type: ignore[arg-type]


class TestValidateShape:
    def test_pass_when_constraints_satisfied(self):
        s = make_shape(
            constraints=(Constraint(property=HAS_AGE, min_count=1, datatype="integer"),)
        )
        r = validate_shape(s, {"has_age": (25,)})
        assert r.outcome is ValidationOutcome.PASS
        assert r.passed
        assert r.violations == ()

    def test_fail_on_missing_required_property(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, min_count=1),))
        r = validate_shape(s, {"has_name": ("x",)})
        assert r.outcome is ValidationOutcome.FAIL
        assert not r.passed
        assert len(r.violations) == 1
        assert "has_age" in r.violations[0]

    def test_fail_on_max_count_exceeded(self):
        s = make_shape(constraints=(Constraint(property=HAS_NAME, max_count=2),))
        r = validate_shape(s, {"has_name": ("a", "b", "c")})
        assert r.outcome is ValidationOutcome.FAIL

    def test_fail_on_wrong_datatype(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, datatype="integer"),))
        # bool is an int subclass; must be rejected as adversarial.
        r = validate_shape(s, {"has_age": (True,)})
        assert r.outcome is ValidationOutcome.FAIL

    def test_pass_on_boolean_datatype(self):
        s = make_shape(constraints=(Constraint(property=HAS_NAME, datatype="boolean"),))
        r = validate_shape(s, {"has_name": (True,)})
        assert r.outcome is ValidationOutcome.PASS

    def test_decimal_accepts_int_and_float_rejects_bool(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, datatype="decimal"),))
        assert validate_shape(s, {"has_age": (2.5,)}).outcome is ValidationOutcome.PASS
        assert validate_shape(s, {"has_age": (2,)}).outcome is ValidationOutcome.PASS
        assert validate_shape(s, {"has_age": (True,)}).outcome is ValidationOutcome.FAIL

    def test_unknown_when_shape_underspecified(self):
        # No constraints -> abstain (UNKNOWN), never a guessed verdict.
        s = make_shape(constraints=())
        r = validate_shape(s, {})
        assert r.outcome is ValidationOutcome.UNKNOWN
        assert not r.passed
        assert r.uncertainty is not None

    def test_unknown_is_a_result_not_an_error(self):
        s = make_shape(constraints=())
        r = validate_shape(s, {})
        assert isinstance(r, ValidationResult)

    def test_result_carries_provenance_and_version(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, min_count=1),))
        r = validate_shape(s, {"has_age": (25,)})
        assert r.provenance == s.provenance
        assert r.version == s.version
        assert r.shape == s.id

    def test_deterministic_and_idempotent(self):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, min_count=1),))
        r1 = validate_shape(s, {"has_age": (25,)})
        r2 = validate_shape(s, {"has_age": (25,)})
        assert r1 == r2
        assert r1.id == r2.id

    def test_non_shape_rejected(self):
        with pytest.raises(MalformedInputError):
            validate_shape("not a shape", {})  # type: ignore[arg-type]

    def test_non_mapping_rejected(self):
        s = make_shape()
        with pytest.raises(MalformedInputError):
            validate_shape(s, [])  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("values", "expected_fragment"),
        [
            ({1: (25,)}, "property keys"),
            ({"": (25,)}, "property keys"),
            ({"has_age": [25]}, "property values"),
            ({"has_age": "25"}, "property values"),
        ],
    )
    def test_malformed_property_value_container_rejected(
        self, values, expected_fragment
    ):
        s = make_shape(constraints=(Constraint(property=HAS_AGE, min_count=1),))
        with pytest.raises(MalformedInputError, match=expected_fragment):
            validate_shape(s, values)
