"""Shared test helpers for the ontology module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version


def ent(value: str) -> Id:
    """An ENTITY-kind Id (used for vocabulary entry identity)."""
    return Id(IdKind.ENTITY, value)


def term_id(value: str) -> Id:
    return Id(IdKind.ONTOLOGY_TERM, value)


def class_id(value: str) -> Id:
    return Id(IdKind.ONTOLOGY_CLASS, value)


def property_id(value: str) -> Id:
    return Id(IdKind.ONTOLOGY_PROPERTY, value)


def shape_id(value: str) -> Id:
    return Id(IdKind.ONTOLOGY_SHAPE, value)


def mapping_id(value: str) -> Id:
    return Id(IdKind.ONTOLOGY_MAPPING, value)


def activity_id(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
