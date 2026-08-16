"""Path value-type invariants: walk shape, kinds, simple-path rule."""

import pytest
from conftest import edge_id, node_id, path_id, prov, result_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from graph import Path


def make_path(nodes, edges, **kw):
    defaults = {"id": path_id("p1"), "version": Version(1), "provenance": prov()}
    defaults.update(kw)
    return Path(**defaults, nodes=nodes, edges=edges)


class TestPathConstruction:
    def test_trivial_path_is_valid(self):
        p = make_path((node_id("n1"),), ())
        assert p.length == 0
        assert p.nodes == (node_id("n1"),)

    def test_longer_walk_is_valid(self):
        p = make_path(
            (node_id("n1"), node_id("n2"), node_id("n3")),
            (edge_id("e1"), edge_id("e2")),
        )
        assert p.length == 2


class TestPathValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_path((node_id("n1"),), (), id=result_id("r1"))

    def test_empty_nodes_rejected(self):
        with pytest.raises(MalformedInputError):
            make_path((), ())

    def test_edges_count_must_be_nodes_minus_one(self):
        with pytest.raises(MalformedInputError):
            make_path((node_id("n1"), node_id("n2")), ())

    def test_node_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            make_path((Id(IdKind.CLAIM, "c1"),), ())

    def test_edge_must_be_edge_kind(self):
        with pytest.raises(MalformedInputError):
            make_path(
                (node_id("n1"), node_id("n2")),
                (Id(IdKind.CLAIM, "c1"),),
            )

    def test_repeated_node_rejected(self):
        # simple paths only: a walk that revisits a node is not supported
        with pytest.raises(MalformedInputError):
            make_path(
                (node_id("n1"), node_id("n2"), node_id("n1")),
                (edge_id("e1"), edge_id("e2")),
            )

    def test_overlong_path_is_resource_limit(self):
        nodes = tuple(node_id(f"n{i}") for i in range(70))
        edges = tuple(edge_id(f"e{i}") for i in range(69))
        with pytest.raises(ResourceLimitError):
            make_path(nodes, edges)

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Path(
                id=path_id("p1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                nodes=(node_id("n1"),),
                edges=(),
            )
