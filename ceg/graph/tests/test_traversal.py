"""Traversal baseline behavior: path enumeration, determinism, identity, failures."""

import pytest
from conftest import (
    activity_id,
    edge_id,
    graph_id,
    node_id,
    node_record,
    path_id,
    prov,
    query_id,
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
    Path,
    Query,
    TraversalActivity,
    TraversalResult,
    traverse,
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
        edge("n2", "n4", "e3"),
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


def make_query(**kw):
    defaults = {
        "id": query_id("q1"),
        "version": Version(1),
        "provenance": prov("query-p"),
        "start": node_id("n1"),
        "max_depth": 2,
    }
    defaults.update(kw)
    return Query(**defaults)


def make_activity(**kw):
    defaults = {
        "id": activity_id("traverse"),
        "version": Version(1),
        "provenance": prov("act-p"),
        "method": "ceg.graph.depth-first-simple",
    }
    defaults.update(kw)
    return TraversalActivity(**defaults)


class TestTraversalBehavior:
    def test_enumerates_simple_paths_up_to_depth(self):
        r = traverse(make_graph(), make_query(), make_activity())
        # trivial + depth1 + two depth2 paths
        assert len(r.paths) == 4
        assert [p.nodes for p in r.paths] == [
            (node_id("n1"),),
            (node_id("n1"), node_id("n2")),
            (node_id("n1"), node_id("n2"), node_id("n3")),
            (node_id("n1"), node_id("n2"), node_id("n4")),
        ]
        # each path carries its edges in walk order
        assert r.paths[3].edges == (Id(IdKind.EDGE, "e1"), Id(IdKind.EDGE, "e3"))

    def test_zero_depth_returns_trivial_path(self):
        r = traverse(
            make_graph(),
            make_query(max_depth=0),
            make_activity(),
        )
        assert len(r.paths) == 1
        assert r.paths[0].nodes == (node_id("n1"),)
        assert r.paths[0].edges == ()

    def test_cycle_does_not_recurse(self):
        # n3 -> n1 closes a cycle; simple paths avoid revisiting nodes
        g = make_graph(edges=make_graph().edges + (edge("n3", "n1", "e4"),))
        r = traverse(g, make_query(), make_activity())
        assert len(r.paths) == 4
        assert all(len(set(p.nodes)) == len(p.nodes) for p in r.paths)

    def test_isolated_start_returns_trivial_path(self):
        # a node with no outgoing edges yields only the trivial path
        g = make_graph()
        r = traverse(g, make_query(start=node_id("n3")), make_activity())
        assert len(r.paths) == 1
        assert r.paths[0].nodes == (node_id("n3"),)

    def test_deterministic_ordering_and_identity(self):
        g = make_graph()
        q = make_query()
        a = make_activity()
        r1 = traverse(g, q, a)
        r2 = traverse(g, q, a)
        assert [p.nodes for p in r1.paths] == [p.nodes for p in r2.paths]
        assert [p.id for p in r1.paths] == [p.id for p in r2.paths]
        assert r1.id == r2.id

    def test_result_identity_binds_activity_and_versions(self):
        r1 = traverse(make_graph(), make_query(), make_activity())
        r2 = traverse(
            make_graph(),
            make_query(),
            make_activity(version=Version(2)),
        )
        assert r1.id != r2.id
        assert r1.paths[0].id != r2.paths[0].id

    def test_result_preserves_envelope_and_inputs(self):
        g = make_graph()
        q = make_query()
        a = make_activity()
        r = traverse(g, q, a)
        assert isinstance(r, TraversalResult)
        assert r.graph == g.id
        assert r.graph_version == g.version
        assert r.start == q.start
        assert r.query == q.id
        assert r.query_version == q.version
        assert r.activity == a.id
        assert r.method == a.method
        assert r.provenance == a.provenance
        assert isinstance(r.provenance, ProvenanceRef)
        assert r.paths[0].provenance == a.provenance

    def test_max_depth_bounds_path_length(self):
        g = make_graph()
        r = traverse(g, make_query(max_depth=1), make_activity())
        assert all(p.length <= 1 for p in r.paths)
        assert len(r.paths) == 2  # trivial + depth1


class TestTraversalFailures:
    def test_start_absent_from_graph_is_malformed(self):
        with pytest.raises(MalformedInputError):
            traverse(make_graph(), make_query(start=node_id("nX")), make_activity())

    def test_wrong_graph_type_rejected(self):
        with pytest.raises(MalformedInputError):
            traverse("not a graph", make_query(), make_activity())  # type: ignore[arg-type]

    def test_wrong_query_type_rejected(self):
        with pytest.raises(MalformedInputError):
            traverse(make_graph(), "not a query", make_activity())  # type: ignore[arg-type]

    def test_wrong_activity_type_rejected(self):
        with pytest.raises(MalformedInputError):
            traverse(make_graph(), make_query(), "not an activity")  # type: ignore[arg-type]

    def test_shared_provenance_rejected(self):
        with pytest.raises(MalformedInputError):
            traverse(
                make_graph(provenance=prov("act-p")),
                make_query(provenance=prov("query-p")),
                make_activity(),
            )

    def test_shared_provenance_query_rejected(self):
        with pytest.raises(MalformedInputError):
            traverse(
                make_graph(provenance=prov("graph-p")),
                make_query(provenance=prov("act-p")),
                make_activity(),
            )

    def test_resource_limit_on_explosion(self):
        # a complete DAG over 15 nodes yields 2^14 = 16384 simple paths > bound
        nodes = tuple(node_record(f"n{i}") for i in range(1, 16))
        edges = tuple(
            edge(f"n{i}", f"n{j}", f"e{i}-{j}")
            for i in range(1, 15)
            for j in range(i + 1, 16)
        )
        g = Graph(
            id=graph_id("big"),
            version=Version(1),
            provenance=prov("big-p"),
            nodes=nodes,
            edges=edges,
        )
        with pytest.raises(ResourceLimitError):
            traverse(g, make_query(start=node_id("n1"), max_depth=64), make_activity())


class TestTraversalResultValue:
    def test_wrong_result_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            TraversalResult(
                id=Id(IdKind.CLAIM, "c1"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                start=node_id("n1"),
                query=query_id("q1"),
                query_version=Version(1),
                paths=(),
                activity=activity_id("traverse"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )

    def test_paths_must_be_path_records(self):
        with pytest.raises(MalformedInputError):
            TraversalResult(
                id=Id(IdKind.RESULT, "r"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                start=node_id("n1"),
                query=query_id("q1"),
                query_version=Version(1),
                paths=("x",),  # type: ignore[arg-type]
                activity=activity_id("traverse"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )

    @pytest.mark.parametrize(
        "path",
        (
            Path(
                id=path_id("wrong-start"),
                version=Version(1),
                provenance=prov(),
                nodes=(node_id("n2"),),
                edges=(),
            ),
            Path(
                id=path_id("wrong-envelope"),
                version=Version(2),
                provenance=prov(),
                nodes=(node_id("n1"), node_id("n2")),
                edges=(edge_id("e1"),),
            ),
        ),
    )
    def test_path_start_and_envelope_must_match_result(self, path):
        with pytest.raises(MalformedInputError):
            TraversalResult(
                id=Id(IdKind.RESULT, "r"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                start=node_id("n1"),
                query=query_id("q1"),
                query_version=Version(1),
                paths=(path,),
                activity=activity_id("traverse"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )

    def test_duplicate_path_identities_rejected(self):
        path = Path(
            id=path_id("p1"),
            version=Version(1),
            provenance=prov(),
            nodes=(node_id("n1"),),
            edges=(),
        )
        with pytest.raises(MalformedInputError, match="duplicate"):
            TraversalResult(
                id=Id(IdKind.RESULT, "r"),
                graph=graph_id("g1"),
                graph_version=Version(1),
                start=node_id("n1"),
                query=query_id("q1"),
                query_version=Version(1),
                paths=(path, path),
                activity=activity_id("traverse"),
                method="m",
                version=Version(1),
                provenance=prov(),
            )
