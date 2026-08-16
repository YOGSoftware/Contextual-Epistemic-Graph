"""Transformation baseline behavior: induction, determinism, identity, failures."""

import pytest
from conftest import (
    activity_id,
    graph_id,
    node_id,
    node_record,
    prov,
    term_record,
)
from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from graph import (
    Edge,
    Graph,
    Subgraph,
    SubgraphResult,
    TransformActivity,
    induce_subgraph,
)


def edge(source: str, target: str, value: str) -> Edge:
    return Edge(
        id=Id(IdKind.EDGE, value),
        version=Version(1),
        provenance=prov(f"edge-{value}"),
        source=node_id(source),
        target=node_id(target),
        relation=term_record("depends"),
    )


def make_graph(**kw):
    nodes = (
        node_record("n1"),
        node_record("n2"),
        node_record("n3"),
        node_record("n4"),
    )
    edges = (
        edge("n1", "n2", "e1"),
        edge("n2", "n3", "e2"),
        edge("n1", "n3", "e3"),
    )
    defaults = {
        "id": graph_id("g1"),
        "version": Version(1),
        "provenance": prov("graph-p"),
        "nodes": nodes,
        "edges": edges,
    }
    defaults.update(kw)
    return Graph(**defaults)


def make_activity(**kw):
    defaults = {
        "id": activity_id("induce"),
        "version": Version(1),
        "provenance": prov("act-p"),
        "method": "ceg.graph.induced-subgraph",
    }
    defaults.update(kw)
    return TransformActivity(**defaults)


class TestInductionBehavior:
    def test_induces_subgraph_over_selected_nodes(self):
        r = induce_subgraph(
            make_graph(),
            (node_id("n1"), node_id("n2")),
            make_activity(),
        )
        # edges e1 (n1->n2) kept; e2/e3 dropped because n3 not selected
        assert r.subgraph.nodes == (node_id("n1"), node_id("n2"))
        assert r.subgraph.edges == (Id(IdKind.EDGE, "e1"),)

    def test_empty_selection_yields_empty_subgraph(self):
        r = induce_subgraph(make_graph(), (), make_activity())
        assert r.subgraph.nodes == ()
        assert r.subgraph.edges == ()

    def test_selection_order_does_not_change_identity(self):
        a = make_activity()
        g = make_graph()
        r1 = induce_subgraph(g, (node_id("n1"), node_id("n2")), a)
        r2 = induce_subgraph(g, (node_id("n2"), node_id("n1")), a)
        assert r1.subgraph.id == r2.subgraph.id  # sorted selection in digest
        assert r1.id == r2.id
        assert r1.subgraph.nodes == r2.subgraph.nodes
        assert r1.subgraph == r2.subgraph

    def test_deterministic_reproducible_projection(self):
        r1 = induce_subgraph(
            make_graph(), (node_id("n1"), node_id("n2")), make_activity()
        )
        r2 = induce_subgraph(
            make_graph(), (node_id("n1"), node_id("n2")), make_activity()
        )
        # derived ids are deterministic over immutable inputs; only the
        # envelope timestamp (now) differs between calls
        assert r1.subgraph.id == r2.subgraph.id
        assert r1.subgraph.nodes == r2.subgraph.nodes
        assert r1.subgraph.edges == r2.subgraph.edges
        assert r1.id == r2.id

    def test_result_preserves_envelope_and_inputs(self):
        g = make_graph()
        a = make_activity()
        r = induce_subgraph(g, (node_id("n1"), node_id("n2")), a)
        assert isinstance(r, SubgraphResult)
        assert isinstance(r.subgraph, Subgraph)
        assert r.graph == g.id
        assert r.graph_version == g.version
        assert r.activity == a.id
        assert r.method == a.method
        assert r.provenance == a.provenance
        assert isinstance(r.provenance, ProvenanceRef)
        assert r.subgraph.provenance == a.provenance
        # projection never mutates the source graph
        assert len(g.edges) == 3

    def test_result_identity_binds_activity_and_versions(self):
        r1 = induce_subgraph(make_graph(), (node_id("n1"),), make_activity())
        r2 = induce_subgraph(
            make_graph(), (node_id("n1"),), make_activity(version=Version(2))
        )
        assert r1.id != r2.id
        assert r1.subgraph.id != r2.subgraph.id


class TestInductionFailures:
    def test_wrong_graph_type_rejected(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph("not a graph", (node_id("n1"),), make_activity())  # type: ignore[arg-type]

    def test_selection_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph(
                make_graph(),
                (Id(IdKind.CLAIM, "c1"),),
                make_activity(),
            )

    def test_selection_repeats_node_rejected(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph(
                make_graph(),
                (node_id("n1"), node_id("n1")),
                make_activity(),
            )

    def test_selection_absent_from_graph_rejected(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph(
                make_graph(),
                (node_id("nX"),),
                make_activity(),
            )

    def test_wrong_activity_type_rejected(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph(make_graph(), (node_id("n1"),), "not an activity")  # type: ignore[arg-type]

    def test_shared_provenance_rejected(self):
        with pytest.raises(MalformedInputError):
            induce_subgraph(
                make_graph(provenance=prov("act-p")),
                (node_id("n1"),),
                make_activity(),
            )

    def test_resource_limit_on_selection(self):
        node_ids = tuple(node_id(f"n{i}") for i in range(5000))
        with pytest.raises(ResourceLimitError):
            induce_subgraph(make_graph(), node_ids, make_activity())


class TestSubgraphResultValue:
    def test_wrong_result_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            SubgraphResult(
                id=Id(IdKind.CLAIM, "c1"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                subgraph=Subgraph(
                    id=Id(IdKind.SUBGRAPH, "s1"),
                    version=Version(1),
                    provenance=prov(),
                    nodes=(),
                    edges=(),
                ),
                activity=activity_id("induce"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )

    def test_subgraph_must_be_subgraph_record(self):
        with pytest.raises(MalformedInputError):
            SubgraphResult(
                id=Id(IdKind.RESULT, "r"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                subgraph="not a subgraph",  # type: ignore[arg-type]
                activity=activity_id("induce"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )

    @pytest.mark.parametrize(
        ("subgraph_version", "subgraph_provenance"),
        ((Version(2), prov()), (Version(1), prov("other"))),
    )
    def test_subgraph_envelope_must_match_result(
        self, subgraph_version, subgraph_provenance
    ):
        with pytest.raises(MalformedInputError):
            SubgraphResult(
                id=Id(IdKind.RESULT, "r"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                subgraph=Subgraph(
                    id=Id(IdKind.SUBGRAPH, "s1"),
                    version=subgraph_version,
                    provenance=subgraph_provenance,
                    nodes=(),
                    edges=(),
                ),
                activity=activity_id("induce"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )
