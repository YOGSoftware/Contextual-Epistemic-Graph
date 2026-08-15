"""Cross-module integration contracts for core -> ontology -> context -> models."""

from conftest import activity, prov
from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property, Term

from models import (
    Approximation,
    ApproximationRelation,
    Assumption,
    Model,
    Prediction,
    ValidityDomain,
    assess_approximation,
)


def test_vocabulary_context_and_provenance_survive_model_assessment_boundary():
    property_provenance = prov("property-anchor")
    axis = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "speed-regime"),
        version=Version(4),
        provenance=property_provenance,
        label="speed regime",
    )
    context_provenance = prov("context-anchor")
    scope = Context(
        id=Id(IdKind.CONTEXT, "low-speed"),
        version=Version(5),
        provenance=context_provenance,
        dimensions=(Dimension(property=axis, value="v/c < 0.01"),),
    )
    domain = ValidityDomain("low-speed weak-field regime", context=scope)
    broad = Model(
        id=Id(IdKind.MODEL, "relativity"),
        version=Version(2),
        provenance=prov("relativity-anchor"),
        assumptions=(),
        parameters=("metric",),
        predictions=(),
    )
    narrow = Model(
        id=Id(IdKind.MODEL, "newtonian"),
        version=Version(7),
        provenance=prov("newtonian-anchor"),
        assumptions=(),
        parameters=("mass", "force"),
        predictions=(Prediction("orbit", context=scope),),
        validity=domain,
        approximations=(
            Approximation(
                broader=broad.id,
                broader_version=broad.version,
                validity=domain,
            ),
        ),
    )

    result = assess_approximation(narrow, broad, activity("integration"))

    carried = result.validity[0].context
    assert result.relation is ApproximationRelation.APPROXIMATES
    assert result.narrow == narrow.id
    assert result.narrow_version == Version(7)
    assert result.broad_version == Version(2)
    assert carried is scope
    assert carried.provenance == context_provenance
    assert carried.dimensions[0].property is axis
    assert carried.dimensions[0].property.version == Version(4)
    assert carried.dimensions[0].property.provenance == property_provenance


def test_assumption_preserves_ontology_term_identity_version_and_provenance():
    ontology_provenance = ProvenanceRef(Id(IdKind.PROVENANCE, "term-anchor"))
    vocabulary = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "weak-field"),
        version=Version(3),
        provenance=ontology_provenance,
        label="weak field",
    )
    assumption = Assumption(
        id=Id(IdKind.ASSUMPTION, "weak-field-assumption"),
        version=Version(2),
        provenance=prov("assumption-anchor"),
        text="the gravitational field is weak",
        term=vocabulary,
    )
    model = Model(
        id=Id(IdKind.MODEL, "m"),
        version=Version(1),
        provenance=prov("model-anchor"),
        assumptions=(assumption,),
        parameters=(),
        predictions=(),
    )

    carried = model.assumptions[0].term
    assert carried is vocabulary
    assert carried.id.kind is IdKind.ONTOLOGY_TERM
    assert carried.version == Version(3)
    assert carried.provenance == ontology_provenance
