"""Subgraph value-type invariants: kinds, uniqueness, bounds."""

import pytest
from conftest import edge_id, node_id, prov, result_id, subgraph_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from graph import Subgraph


class TestSubgraphConstruction:
    def test_empty_subgraph_is_valid(self):
        s = Subgraph(
            id=subgraph_id("s1"),
            version=Version(1),
            provenance=prov(),
            nodes=(),
            edges=(),
        )
        assert s.nodes == ()
        assert s.edges == ()


class TestSubgraphValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            Subgraph(
                id=result_id("r1"),
                version=Version(1),
                provenance=prov(),
                nodes=(),
                edges=(),
            )

    def test_nodes_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=prov(),
                nodes=(Id(IdKind.CLAIM, "c1"),),
                edges=(),
            )

    def test_edges_must_be_edge_kind(self):
        with pytest.raises(MalformedInputError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_id("n1"),),
                edges=(Id(IdKind.CLAIM, "c1"),),
            )

    def test_duplicate_nodes_rejected(self):
        with pytest.raises(MalformedInputError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_id("n1"), node_id("n1")),
                edges=(),
            )

    def test_duplicate_edges_rejected(self):
        with pytest.raises(MalformedInputError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_id("n1"), node_id("n2")),
                edges=(edge_id("e1"), edge_id("e1")),
            )

    def test_overlong_nodes_is_resource_limit(self):
        nodes = tuple(node_id(f"n{i}") for i in range(5000))
        with pytest.raises(ResourceLimitError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=prov(),
                nodes=nodes,
                edges=(),
            )

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Subgraph(
                id=subgraph_id("s1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                nodes=(),
                edges=(),
            )
