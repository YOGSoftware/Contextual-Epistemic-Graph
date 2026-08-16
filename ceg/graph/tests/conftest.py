"""Shared test helpers for the graph module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Term

from graph import Node


def node_id(value: str) -> Id:
    return Id(IdKind.NODE, value)


def edge_id(value: str) -> Id:
    return Id(IdKind.EDGE, value)


def graph_id(value: str) -> Id:
    return Id(IdKind.GRAPH, value)


def path_id(value: str) -> Id:
    return Id(IdKind.PATH, value)


def subgraph_id(value: str) -> Id:
    return Id(IdKind.SUBGRAPH, value)


def query_id(value: str) -> Id:
    return Id(IdKind.QUERY, value)


def result_id(value: str) -> Id:
    return Id(IdKind.RESULT, value)


def activity_id(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def term_record(
    value: str, version: Version | None = None, label: str | None = None
) -> Term:
    return Term(
        id=Id(IdKind.ONTOLOGY_TERM, value),
        version=version or Version(1),
        provenance=prov(f"term-{value}"),
        label=label or value,
    )


def node_record(
    value: str,
    version: Version | None = None,
    label: str | None = None,
    entity: Id | None = None,
    entity_version: Version | None = None,
) -> Node:
    return Node(
        id=node_id(value),
        version=version or Version(1),
        provenance=prov(f"node-{value}"),
        label=label or value,
        entity=entity,
        entity_version=entity_version,
    )


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
