"""Graph container invariants: construction, structural integrity, helpers."""

import pytest
from conftest import graph_id, node_id, node_record, prov, result_id, term_record
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from graph import Edge, Graph


def edge(source: str, target: str, value: str = "e"):
    return Edge(
        id=Id(IdKind.EDGE, f"{value}-{source}-{target}"),
        version=Version(1),
        provenance=prov(f"edge-{source}-{target}"),
        source=node_id(source),
        target=node_id(target),
        relation=term_record("depends"),
    )


class TestGraphConstruction:
    def test_empty_graph_is_valid(self):
        g = Graph(id=graph_id("g1"), version=Version(1), provenance=prov())
        assert g.nodes == ()
        assert g.edges == ()

    def test_graph_with_nodes_and_edges(self):
        n1, n2, n3 = node_record("n1"), node_record("n2"), node_record("n3")
        e1 = edge("n1", "n2")
        e2 = edge("n2", "n3")
        g = Graph(
            id=graph_id("g1"),
            version=Version(1),
            provenance=prov(),
            nodes=(n1, n2, n3),
            edges=(e1, e2),
        )
        assert g.node_by_id(node_id("n1")) is n1
        assert g.node_by_id(node_id("nX")) is None
        assert g.edges_from(node_id("n1")) == (e1,)
        assert g.edges_from(node_id("n2")) == (e2,)
        assert g.edges_from(node_id("n3")) == ()

    def test_helpers_reject_non_node_ids(self):
        g = Graph(id=graph_id("g1"), version=Version(1), provenance=prov())
        with pytest.raises(MalformedInputError):
            g.node_by_id(Id(IdKind.CLAIM, "c1"))
        with pytest.raises(MalformedInputError):
            g.edges_from("n1")  # type: ignore[arg-type]


class TestGraphValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            Graph(id=result_id("r1"), version=Version(1), provenance=prov())

    def test_nodes_must_be_node_records(self):
        with pytest.raises(MalformedInputError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                nodes=("n1",),  # type: ignore[arg-type]
            )

    def test_edges_must_be_edge_records(self):
        with pytest.raises(MalformedInputError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                edges=("e1",),  # type: ignore[arg-type]
            )

    def test_duplicate_node_identity_rejected(self):
        with pytest.raises(MalformedInputError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_record("n1"), node_record("n1")),
            )

    def test_duplicate_edge_identity_rejected(self):
        e = edge("n1", "n2")
        with pytest.raises(MalformedInputError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_record("n1"), node_record("n2")),
                edges=(e, e),
            )

    def test_edge_endpoint_must_exist_in_graph(self):
        # an edge referencing a node not present is structurally invalid
        with pytest.raises(MalformedInputError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_record("n1"),),
                edges=(edge("n1", "n2"),),
            )

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            Graph(id=graph_id("g1"), version=Version(1), provenance=prov(), label="")

    def test_overlong_label_is_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Graph(
                id=graph_id("g1"),
                version=Version(1),
                provenance=prov(),
                label="x" * 2048,
            )

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Graph(id=graph_id("g1"), version=Version(1), provenance=None)  # type: ignore[arg-type]
