"""Shared test helpers for the retrieval module."""

import pytest
from core import Id, IdKind, ProvenanceRef, Version
from graph import Graph, Node

from retrieval import Query, RetrievalActivity


def node_id(value: str) -> Id:
    return Id(IdKind.NODE, value)


def graph_id(value: str) -> Id:
    return Id(IdKind.GRAPH, value)


def query_id(value: str) -> Id:
    return Id(IdKind.QUERY, value)


def candidate_id(value: str) -> Id:
    return Id(IdKind.CANDIDATE, value)


def ranking_id(value: str) -> Id:
    return Id(IdKind.RANKING, value)


def index_id(value: str) -> Id:
    return Id(IdKind.INDEX_VERSION, value)


def activity_id(value: str) -> Id:
    return Id(IdKind.ACTIVITY, value)


def prov(value: str = "p1") -> ProvenanceRef:
    """A provenance reference anchored to a PROVENANCE-kind Id."""
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def node_record(
    value: str,
    version: Version | None = None,
    label: str | None = None,
    entity: Id | None = None,
    entity_version: Version | None = None,
    provenance: ProvenanceRef | None = None,
) -> Node:
    return Node(
        id=node_id(value),
        version=version or Version(1),
        provenance=provenance or prov(f"node-{value}"),
        label=label or value,
        entity=entity,
        entity_version=entity_version,
    )


def make_graph(**kw):
    """A minimal valid graph over the given node records.

    Accepts ``value`` (the graph Id value) and ``provenance`` as convenience
    overrides alongside the Graph fields.
    """
    defaults = {
        "version": Version(1),
        "provenance": prov("graph-g1"),
        "nodes": (),
        "edges": (),
    }
    defaults.update(kw)
    value = defaults.pop("value", "g1")
    provenance = defaults.pop("provenance", None)
    if provenance is not None:
        defaults["provenance"] = provenance
    defaults["id"] = graph_id(value)
    return Graph(**defaults)


def make_query(**kw):
    """A minimal candidate-retrieval query.

    Accepts ``value`` (the Query Id value) as a convenience override.
    """
    defaults = {
        "version": Version(1, 0, 0),
        "provenance": prov("query-q1"),
        "terms": ("lion", "africa"),
        "max_candidates": 10,
    }
    defaults.update(kw)
    value = defaults.pop("value", "q1")
    defaults["id"] = query_id(value)
    return Query(**defaults)


def make_activity(**kw):
    """A minimal retrieval activity.

    Accepts ``value`` (the activity Id value) as a convenience override.
    """
    defaults = {
        "version": Version(1, 0, 0),
        "provenance": prov("activity-a1"),
        "method": "lexical-recall-v1",
    }
    defaults.update(kw)
    value = defaults.pop("value", "a1")
    defaults["id"] = activity_id(value)
    return RetrievalActivity(**defaults)


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()
