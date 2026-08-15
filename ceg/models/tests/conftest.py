"""Shared fixtures for the models module."""

from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property, Term

from models import (
    ApproximationActivity,
    Assumption,
    Model,
    Prediction,
    Theory,
    ValidityDomain,
)


def prov(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def term(value: str = "low-speed") -> Term:
    return Term(
        id=Id(IdKind.ONTOLOGY_TERM, value),
        version=Version(1),
        provenance=prov(f"ontology-term-{value}"),
        label=value,
    )


def property_record(value: str = "regime") -> Property:
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, value),
        version=Version(2),
        provenance=prov(f"ontology-property-{value}"),
        label=value,
    )


def context_record(value: str = "weak-field") -> Context:
    return Context(
        id=Id(IdKind.CONTEXT, value),
        version=Version(3),
        provenance=prov(f"context-{value}"),
        dimensions=(Dimension(property=property_record(), value=value),),
        label=value,
    )


def assumption_record(
    value: str = "a1", *, version: Version | None = None
) -> Assumption:
    return Assumption(
        id=Id(IdKind.ASSUMPTION, value),
        version=version or Version(1),
        provenance=prov(f"assumption-{value}-{version or Version(1)}"),
        text="velocities are much lower than the speed of light",
        term=term(),
    )


def model_record(
    value: str = "newtonian",
    *,
    version: Version | None = None,
    validity: ValidityDomain | None = None,
    approximations=(),
) -> Model:
    return Model(
        id=Id(IdKind.MODEL, value),
        version=version or Version(1),
        provenance=prov(f"model-{value}-{version or Version(1)}"),
        assumptions=(assumption_record(f"{value}-assumption"),),
        parameters=("mass", "force"),
        predictions=(
            Prediction(
                "trajectory",
                target=Id(IdKind.CLAIM, f"{value}-trajectory"),
                context=context_record(),
                probability=0.9,
            ),
        ),
        validity=validity,
        approximations=approximations,
        label=value,
    )


def theory_record(
    value: str = "relativity", *, version: Version | None = None
) -> Theory:
    return Theory(
        id=Id(IdKind.MODEL, value),
        version=version or Version(1),
        provenance=prov(f"theory-{value}-{version or Version(1)}"),
        assumptions=(assumption_record(f"{value}-assumption"),),
        parameters=("metric",),
        predictions=(Prediction("perihelion precession"),),
        label=value,
        principles=("equivalence principle", "general covariance"),
    )


def activity(value: str = "assessment") -> ApproximationActivity:
    return ApproximationActivity(
        id=Id(IdKind.ACTIVITY, value),
        version=Version(1),
        provenance=prov(f"activity-{value}"),
        method="declared-approximation-v1",
    )
