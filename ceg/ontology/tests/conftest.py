"""Shared test helpers for the ontology module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version


def ent(value: str) -> Id:
    """An ENTITY-kind Id (used for vocabulary entry identity)."""
    return Id(IdKind.ENTITY, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
