"""Cross-module contract with core and ontology.

Graph consumes the canonical core types (Id, Version, ProvenanceRef, typed
failures) and the ontology Term for edge relations; it preserves them on its
envelope and results, and propagates core typed failures unchanged.
"""

import pytest
from conftest import activity_id, node_id, prov, term_record
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
)

from graph import (
    Edge,
    Graph,
    Node,
    Query,
    TransformActivity,
    TraversalActivity,
    induce_subgraph,
    traverse,
)


class TestCoreIntegration:
    def test_graph_uses_canonical_core_types(self):
        n = Node(
            id=node_id("n1"),
            version=Version(1, 2, 3),
            provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "p1")),
            label="claim node",
        )
        assert n.id.kind is IdKind.NODE
        assert isinstance(n.version, Version)
        assert isinstance(n.provenance, ProvenanceRef)
        assert n.version == Version(1, 2, 3)

    def test_missing_provenance_is_core_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                label="x",
            )

    def test_malformed_input_is_core_typed_failure(self):
        with pytest.raises(MalformedInputError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=prov(),
                label=42,  # type: ignore[arg-type]
            )

    def test_edge_relation_is_ontology_term(self):
        # edge types are ontology terms, never free strings
        e = Edge(
            id=Id(IdKind.EDGE, "e1"),
            version=Version(1),
            provenance=prov(),
            source=node_id("n1"),
            target=node_id("n2"),
            relation=term_record("supports"),
        )
        assert e.relation.label == "supports"
        assert e.relation.id.kind is IdKind.ONTOLOGY_TERM

    def test_traverse_preserves_envelope_and_inputs(self):
        n1, n2 = (
            Node(
                id=node_id("n1"), version=Version(1), provenance=prov("p1"), label="a"
            ),
            Node(
                id=node_id("n2"), version=Version(1), provenance=prov("p2"), label="b"
            ),
        )
        e = Edge(
            id=Id(IdKind.EDGE, "e1"),
            version=Version(1),
            provenance=prov("p3"),
            source=node_id("n1"),
            target=node_id("n2"),
            relation=term_record("depends"),
        )
        g = Graph(
            id=Id(IdKind.GRAPH, "g1"),
            version=Version(1),
            provenance=prov("p4"),
            nodes=(n1, n2),
            edges=(e,),
        )
        q = Query(
            id=Id(IdKind.QUERY, "q1"),
            version=Version(1),
            provenance=prov("p5"),
            start=node_id("n1"),
            max_depth=1,
        )
        act = TraversalActivity(
            id=activity_id("t"),
            version=Version(1),
            provenance=prov("p6"),
            method="ceg.graph.simple",
        )
        r = traverse(g, q, act)
        assert isinstance(r.provenance, ProvenanceRef)
        assert r.provenance == act.provenance
        assert r.graph == g.id
        assert r.query == q.id
        assert len(r.paths) == 2

    def test_induce_subgraph_uses_ontology_and_core(self):
        g = Graph(
            id=Id(IdKind.GRAPH, "g1"),
            version=Version(1),
            provenance=prov(),
            nodes=(
                Node(
                    id=node_id("n1"),
                    version=Version(1),
                    provenance=prov("a"),
                    label="x",
                ),
                Node(
                    id=node_id("n2"),
                    version=Version(1),
                    provenance=prov("b"),
                    label="y",
                ),
            ),
            edges=(),
        )
        act = TransformActivity(
            id=activity_id("i"),
            version=Version(1),
            provenance=prov("c"),
            method="ceg.graph.induced",
        )
        r = induce_subgraph(g, (node_id("n1"),), act)
        assert r.subgraph.nodes == (node_id("n1"),)
        assert r.subgraph.edges == ()
