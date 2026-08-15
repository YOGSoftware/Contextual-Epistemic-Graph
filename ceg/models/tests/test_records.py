"""Unit and invariant tests for models value records."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import assumption_record, context_record, model_record, prov, term
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from models import (
    Approximation,
    Assumption,
    Model,
    ModelStatus,
    Prediction,
    Theory,
    ValidityDomain,
)


def test_assumption_is_identified_versioned_and_vocabulary_bound():
    assumption = assumption_record()

    assert assumption.id.kind is IdKind.ASSUMPTION
    assert assumption.version == Version(1)
    assert assumption.provenance.record.kind is IdKind.PROVENANCE
    assert assumption.term is not None
    assert assumption.term.id.kind is IdKind.ONTOLOGY_TERM


def test_assumption_requires_canonical_id_and_provenance():
    with pytest.raises(MalformedInputError, match="ASSUMPTION-kind"):
        Assumption(
            id=Id(IdKind.MODEL, "wrong"),
            version=Version(1),
            provenance=prov("p"),
            text="premise",
        )
    with pytest.raises(MissingProvenanceError):
        Assumption(  # type: ignore[arg-type]
            id=Id(IdKind.ASSUMPTION, "a"),
            version=Version(1),
            provenance=None,
            text="premise",
        )


@pytest.mark.parametrize("text", ["", None, 3])
def test_assumption_rejects_malformed_text(text):
    with pytest.raises(MalformedInputError):
        Assumption(
            id=Id(IdKind.ASSUMPTION, "a"),
            version=Version(1),
            provenance=prov("p"),
            text=text,
        )


def test_assumption_bounds_untrusted_text_and_term_type():
    with pytest.raises(ResourceLimitError):
        Assumption(
            id=Id(IdKind.ASSUMPTION, "a"),
            version=Version(1),
            provenance=prov("p"),
            text="x" * 1_025,
        )
    with pytest.raises(MalformedInputError, match="ontology Term"):
        Assumption(
            id=Id(IdKind.ASSUMPTION, "a"),
            version=Version(1),
            provenance=prov("p"),
            text="premise",
            term="label",  # type: ignore[arg-type]
        )


def test_prediction_preserves_complete_context_and_probability_is_not_truth():
    context = context_record()
    prediction = Prediction(
        "outcome",
        target=Id(IdKind.CLAIM, "claim"),
        context=context,
        probability=0.75,
    )

    assert prediction.context is context
    assert prediction.context.version == Version(3)
    assert prediction.context.provenance == context.provenance
    assert prediction.context.dimensions[0].property.version == Version(2)
    assert prediction.probability == 0.75


@pytest.mark.parametrize("probability", [-0.1, 1.1, float("inf"), float("nan"), 1])
def test_prediction_rejects_invalid_probability(probability):
    with pytest.raises(MalformedInputError):
        Prediction("outcome", probability=probability)


def test_prediction_rejects_wrong_target_and_lossy_context_id():
    with pytest.raises(MalformedInputError, match="CLAIM-kind"):
        Prediction("outcome", target=Id(IdKind.EVIDENCE, "e"))
    with pytest.raises(MalformedInputError, match="context.Context"):
        Prediction("outcome", context=Id(IdKind.CONTEXT, "lossy"))  # type: ignore[arg-type]


def test_validity_domain_preserves_complete_context():
    context = context_record()
    domain = ValidityDomain("low speed and weak field", context=context)

    assert domain.context is context
    assert domain.context.dimensions[0].property.id.kind is IdKind.ONTOLOGY_PROPERTY


def test_validity_domain_rejects_lossy_context_id_and_malformed_conditions():
    with pytest.raises(MalformedInputError, match="context.Context"):
        ValidityDomain("conditions", context=Id(IdKind.CONTEXT, "lossy"))  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        ValidityDomain("")
    with pytest.raises(ResourceLimitError):
        ValidityDomain("x" * 1_025)


def test_model_is_immutable_and_preserves_nested_records():
    model = model_record(
        validity=ValidityDomain("weak field", context=context_record())
    )

    assert model.status is ModelStatus.PROPOSED
    assert model.assumptions[0].term is not None
    assert model.assumptions[0].term.id == term().id
    assert model.predictions[0].context is not None
    assert model.validity is not None
    with pytest.raises(FrozenInstanceError):
        model.label = "changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("assumptions", []),
        ("parameters", None),
        ("predictions", [Prediction("x")]),
        ("approximations", []),
    ],
)
def test_model_component_shape_failures_are_typed(field, value):
    kwargs = {
        "id": Id(IdKind.MODEL, "m"),
        "version": Version(1),
        "provenance": prov("m"),
        "assumptions": (),
        "parameters": (),
        "predictions": (),
    }
    kwargs[field] = value
    with pytest.raises(MalformedInputError):
        Model(**kwargs)


def test_model_rejects_wrong_id_status_and_excess_components():
    base = {
        "version": Version(1),
        "provenance": prov("m"),
        "assumptions": (),
        "parameters": (),
        "predictions": (),
    }
    with pytest.raises(MalformedInputError, match="MODEL-kind"):
        Model(id=Id(IdKind.CLAIM, "m"), **base)
    with pytest.raises(MalformedInputError, match="ModelStatus"):
        Model(id=Id(IdKind.MODEL, "m"), status=None, **base)  # type: ignore[arg-type]
    bounded = dict(base)
    bounded["parameters"] = ("p",) * 1_025
    with pytest.raises(ResourceLimitError):
        Model(id=Id(IdKind.MODEL, "m"), **bounded)


def test_approximation_requires_exact_version_and_rejects_self_reference():
    with pytest.raises(MalformedInputError, match="broader_version"):
        Approximation(
            broader=Id(IdKind.MODEL, "broad"),
            broader_version="1",  # type: ignore[arg-type]
        )
    with pytest.raises(MalformedInputError, match="itself"):
        Model(
            id=Id(IdKind.MODEL, "m"),
            version=Version(1),
            provenance=prov("m"),
            assumptions=(),
            parameters=(),
            predictions=(),
            approximations=(
                Approximation(
                    broader=Id(IdKind.MODEL, "m"),
                    broader_version=Version(1),
                ),
            ),
        )


def test_theory_is_a_model_with_explicit_principles():
    theory = Theory(
        id=Id(IdKind.MODEL, "t"),
        version=Version(1),
        provenance=prov("t"),
        assumptions=(assumption_record(),),
        parameters=(),
        predictions=(),
        principles=("least action",),
    )
    assert isinstance(theory, Model)
    assert theory.principles == ("least action",)


def test_theory_principle_failures_are_typed_and_bounded():
    base = {
        "id": Id(IdKind.MODEL, "t"),
        "version": Version(1),
        "provenance": prov("t"),
        "assumptions": (),
        "parameters": (),
        "predictions": (),
    }
    with pytest.raises(MalformedInputError):
        Theory(principles=None, **base)  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        Theory(principles=("",), **base)
    with pytest.raises(ResourceLimitError):
        Theory(principles=("x" * 1_025,), **base)
