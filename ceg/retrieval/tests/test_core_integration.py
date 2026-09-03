"""Cross-module contract tests: retrieval consumes core, ontology, graph.

Verifies canonical core types (Id kinds, Version, ProvenanceRef, typed
failures), ontology Term edge relations, and graph Graph/Node records flow into
retrieval without violating dependency direction or the "epistemic code never
imports economics" rule.
"""

from conftest import prov
from core import Id, IdKind, ProvenanceRef, Version
from graph import Edge, Graph, Node
from ontology import Term

from retrieval import Candidate, IndexVersion, Query, Ranking, retrieve


def test_retrieval_uses_canonical_core_identity_kinds():
    # The retrieval IdKinds exist on the shared core enum (cross-module
    # contract): candidate / ranking / index_version.
    for kind in (IdKind.CANDIDATE, IdKind.RANKING, IdKind.INDEX_VERSION):
        assert kind in IdKind


def test_retrieval_objects_are_core_versioned_envelopes():
    r = retrieve(
        _graph(),
        Query(
            id=Id(IdKind.QUERY, "q1"),
            version=Version(1, 0, 0),
            provenance=prov("query-q1"),
            terms=("lion",),
            max_candidates=10,
        ),
        _activity(),
    )
    assert isinstance(r, Ranking)
    assert isinstance(r.index, IndexVersion)
    assert isinstance(r.provenance, ProvenanceRef)
    assert isinstance(r.version, Version)
    for c in r.candidates:
        assert isinstance(c, Candidate)


def test_retrieval_recalls_graph_nodes_that_reference_domain_entities():
    # A graph node may reference a core CLAIM entity; retrieval recalls the
    # node as a candidate without equating recall with a truth verdict.
    claim_entity = Id(IdKind.CLAIM, "claim-1")
    node = Node(
        id=Id(IdKind.NODE, "n1"),
        version=Version(1),
        provenance=prov("node-n1"),
        label="lion inhabits africa",
        entity=claim_entity,
        entity_version=Version(1),
    )
    g = Graph(
        id=Id(IdKind.GRAPH, "g1"),
        version=Version(1),
        provenance=prov("graph-g1"),
        nodes=(node,),
    )
    r = retrieve(
        g,
        Query(
            id=Id(IdKind.QUERY, "q1"),
            version=Version(1, 0, 0),
            provenance=prov("query-q1"),
            terms=("lion",),
            max_candidates=10,
        ),
        _activity(),
    )
    assert len(r.candidates) == 1
    assert r.candidates[0].node == node.id
    assert r.candidates[0].node_provenance == node.provenance
    assert (r.candidates[0].entity, r.candidates[0].entity_version) == (
        claim_entity,
        Version(1),
    )
    assert r.graph_provenance == g.provenance
    # Recall is a proposal, not a truth verdict: the candidate score is a match
    # score, and the referenced claim is not marked accepted.
    assert 0.0 <= r.candidates[0].score <= 1.0


def test_retrieval_accepts_graph_with_ontology_term_edges():
    # Graph edges carry ontology Term relations; retrieval runs over the graph
    # structure and pins the graph revision regardless of edges.
    relation = Term(
        id=Id(IdKind.ONTOLOGY_TERM, "depends"),
        version=Version(1),
        provenance=prov("term-depends"),
        label="depends",
    )
    n1 = Node(
        id=Id(IdKind.NODE, "n1"),
        version=Version(1),
        provenance=prov("node-n1"),
        label="lion topic",
    )
    n2 = Node(
        id=Id(IdKind.NODE, "n2"),
        version=Version(1),
        provenance=prov("node-n2"),
        label="africa topic",
    )
    edge = Edge(
        id=Id(IdKind.EDGE, "e1"),
        version=Version(1),
        provenance=prov("edge-e1"),
        source=n1.id,
        target=n2.id,
        relation=relation,
    )
    g = Graph(
        id=Id(IdKind.GRAPH, "g1"),
        version=Version(1),
        provenance=prov("graph-g1"),
        nodes=(n1, n2),
        edges=(edge,),
    )
    r = retrieve(
        g,
        Query(
            id=Id(IdKind.QUERY, "q1"),
            version=Version(1, 0, 0),
            provenance=prov("query-q1"),
            terms=("lion",),
            max_candidates=10,
        ),
        _activity(),
    )
    assert len(r.candidates) == 1
    assert r.candidates[0].node == n1.id


def test_retrieval_does_not_import_economics_or_downstream():
    # Epistemic modules never import economics/governance/downstream consumers.
    import retrieval as retrieval_pkg

    for path in retrieval_pkg.__path__:
        for p in _py_files(path):
            text = p.read_text()
            for mod in ("economics", "governance", "novelty", "ai", "validation"):
                assert f" import {mod}" not in text and f"from {mod}" not in text


def _graph():
    node = Node(
        id=Id(IdKind.NODE, "n1"),
        version=Version(1),
        provenance=prov("node-n1"),
        label="lion inhabits africa",
    )
    return Graph(
        id=Id(IdKind.GRAPH, "g1"),
        version=Version(1),
        provenance=prov("graph-g1"),
        nodes=(node,),
    )


def _activity():
    from retrieval import RetrievalActivity

    return RetrievalActivity(
        id=Id(IdKind.ACTIVITY, "a1"),
        version=Version(1, 0, 0),
        provenance=prov("activity-a1"),
        method="lexical-recall-v1",
    )


def _py_files(pkg_path):
    from pathlib import Path

    return list(Path(pkg_path).glob("*.py"))
