"""Shared test helpers for the context module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property, Term


def ctx(value: str) -> Id:
    """A CONTEXT-kind Id."""
    return Id(IdKind.CONTEXT, value)


def activity_id(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def result_id(value: str) -> Id:
    return Id(IdKind.RESULT, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def property_record(
    value: str,
    version: Version | None = None,
    label: str | None = None,
) -> Property:
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, value),
        version=version or Version(1),
        provenance=prov(f"property-{value}"),
        label=label or value,
    )


def term_record(value: str, version: Version | None = None) -> Term:
    return Term(
        id=Id(IdKind.ONTOLOGY_TERM, value),
        version=version or Version(1),
        provenance=prov(f"term-{value}"),
        label=value,
    )


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
