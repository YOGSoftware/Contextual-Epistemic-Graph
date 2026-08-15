"""Shared test helpers for the evidence module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version

from evidence import SourceLink


def observation(value: str) -> Id:
    return Id(IdKind.OBSERVATION, value)


def claim(value: str) -> Id:
    return Id(IdKind.CLAIM, value)


def evidence_id(value: str) -> Id:
    return Id(IdKind.EVIDENCE, value)


def source(value: str) -> Id:
    return Id(IdKind.SOURCE, value)


def activity(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def result(value: str) -> Id:
    return Id(IdKind.RESULT, value)


def prov(value: str = "p1") -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()


def link(item: Id, src: Id, copies: Id | None = None) -> SourceLink:
    return SourceLink(
        item=item,
        source=src,
        copies=copies,
        copies_version=Version(1) if copies is not None else None,
    )
