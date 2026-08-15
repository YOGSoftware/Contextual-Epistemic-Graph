"""Shared test helpers for the provenance module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version

from provenance import ActivityRevisionRef, EntityRevisionRef


def ent(value: str) -> Id:
    """An ENTITY-kind Id."""
    return Id(IdKind.ENTITY, value)


def activity_id(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def derivation_id(value: str) -> Id:
    return Id(IdKind.DERIVATION, value)


def anchor_id(value: str) -> Id:
    return Id(IdKind.PROVENANCE, value)


def agent(value: str) -> Id:
    """An AGENT-kind Id (used for agent references)."""
    return Id(IdKind.AGENT, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def entity_ref(value: str, version: int = 1) -> EntityRevisionRef:
    return EntityRevisionRef(ent(value), Version(version))


def activity_ref(value: str, version: int = 1) -> ActivityRevisionRef:
    return ActivityRevisionRef(activity_id(value), Version(version))


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
