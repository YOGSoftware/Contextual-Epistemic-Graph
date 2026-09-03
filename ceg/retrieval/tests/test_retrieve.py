"""Retrieval baseline behavior: recall, scoring, ordering, identity, abstention, failures."""

import pytest
from conftest import (
    graph_id,
    make_activity,
    make_graph,
    make_query,
    node_id,
    node_record,
    prov,
    query_id,
)
from core import (
    Id,
    IdKind,
    MalformedInputError,
    Version,
)
from graph import Edge
from ontology import Term

from retrieval import (
    Uncertainty,
    retrieve,
)


def term_record(value: str, label: str | None = None) -> Term:
    return Term(
        id=Id(IdKind.ONTOLOGY_TERM, value),
        version=Version(1),
        provenance=prov(f"term-{value}"),
        label=label or value,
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


def recall_graph(**kw) -> object:
    nodes = (
        node_record("n1", label="Lion inhabits Africa"),
        node_record("n2", label="Tiger inhabits Asia"),
        node_record("n3", label="African lion population"),
        node_record("n4", label="Unrelated astronomy"),
    )
    defaults = {
        "value": "g1",
        "version": Version(1),
        "nodes": nodes,
        "edges": (edge("n1", "n3", "e1"),),
    }
    defaults.update(kw)
    return make_graph(**defaults)


class TestRecallBehavior:
    def test_recalls_matching_nodes(self):
        r = retrieve(recall_graph(), make_query(terms=("lion",)), make_activity())
        assert len(r.candidates) == 2  # n1, n3
        recalled = {c.node.value for c in r.candidates}
        assert recalled == {"n1", "n3"}

    def test_score_is_fraction_of_matched_terms(self):
        # n1 "Lion inhabits Africa" matches both terms (2 of 2) -> 1.0;
        # n3 "African lion population" has "african" (not "africa"), so matches
        # only "lion" (1 of 2) -> 0.5; n2/n4 match none.
        r = retrieve(
            recall_graph(),
            make_query(terms=("lion", "africa")),
            make_activity(),
        )
        by_node = {c.node.value: c.score for c in r.candidates}
        assert by_node["n1"] == pytest.approx(1.0)
        assert by_node["n3"] == pytest.approx(0.5)

    def test_candidates_ordered_by_score_then_node_value(self):
        r = retrieve(recall_graph(), make_query(terms=("lion",)), make_activity())
        # both match "lion" with score 1.0; tiebreak by node value ascending.
        assert [c.node.value for c in r.candidates] == ["n1", "n3"]

    def test_matched_terms_are_canonical_and_sorted(self):
        r = retrieve(
            recall_graph(), make_query(terms=("africa", "lion")), make_activity()
        )
        # n1 "Lion inhabits Africa" matches both terms; matched terms are sorted.
        n1 = next(c for c in r.candidates if c.node.value == "n1")
        assert n1.matched_terms == ("africa", "lion")
        assert n1.score == pytest.approx(1.0)

    def test_case_and_whitespace_normalization(self):
        # Query term "LION" matches label token "lion"; whitespace-stripped terms
        # match.
        r = retrieve(
            recall_graph(),
            make_query(terms=("  LION  ",)),
            make_activity(),
        )
        assert len(r.candidates) == 2

    def test_max_candidates_bound(self):
        r = retrieve(
            recall_graph(),
            make_query(terms=("lion",), max_candidates=1),
            make_activity(),
        )
        assert len(r.candidates) == 1
        assert r.candidates[0].node.value == "n1"
        assert r.candidate_limit == 1
        assert r.total_matches == 2
        assert r.truncated

    def test_empty_candidate_set_is_valid_abstention(self):
        r = retrieve(
            recall_graph(),
            make_query(terms=("zebra",)),
            make_activity(),
        )
        assert r.candidates == ()
        assert r.method == "lexical-recall-v1"
        assert r.total_matches == 0
        assert not r.truncated


class TestParaphraseEdgeCase:
    def test_paraphrase_nodes_recalled_together(self):
        # EXAMPLES.md semantic paraphrase: equivalent scoped wording shares the
        # "lion"/"africa" tokens, so both paraphrases are recalled as candidates.
        g = make_graph(
            nodes=(
                node_record("n1", label="The lion inhabits Africa"),
                node_record("n2", label="Lions are found across Africa"),
            ),
        )
        r = retrieve(g, make_query(terms=("lion", "africa")), make_activity())
        assert {c.node.value for c in r.candidates} == {"n1", "n2"}
        # n1 matches both (1.0), n2 matches both (1.0); tiebreak by value.
        assert [c.node.value for c in r.candidates] == ["n1", "n2"]


class TestDeterminismAndIdentity:
    def test_deterministic_results(self):
        g = recall_graph()
        q = make_query()
        a = make_activity()
        r1 = retrieve(g, q, a)
        r2 = retrieve(g, q, a)
        assert r1.id == r2.id
        assert r1.index.id == r2.index.id
        assert [c.id for c in r1.candidates] == [c.id for c in r2.candidates]

    def test_ranking_identity_binds_versions(self):
        g = recall_graph()
        a = make_activity()
        r1 = retrieve(g, make_query(value="q1", version=Version(1, 0, 0)), a)
        r2 = retrieve(g, make_query(value="q1", version=Version(1, 0, 1)), a)
        assert r1.id != r2.id
        assert r1.candidates[0].id != r2.candidates[0].id

    def test_ranking_identity_binds_graph_revision(self):
        a = make_activity()
        q = make_query()
        g1 = recall_graph(value="g1", version=Version(1))
        g2 = recall_graph(value="g1", version=Version(2))
        r1 = retrieve(g1, q, a)
        r2 = retrieve(g2, q, a)
        assert r1.id != r2.id
        assert r1.index.id != r2.index.id

    def test_index_is_content_addressed(self):
        g1 = recall_graph(value="g1")
        g2 = recall_graph(value="g2")
        r1 = retrieve(g1, make_query(), make_activity())
        r2 = retrieve(g2, make_query(), make_activity())
        assert r1.index.id != r2.index.id
        # Same graph revision -> same index identity.
        r3 = retrieve(g1, make_query(), make_activity())
        assert r1.index.id == r3.index.id

    def test_candidate_identity_binds_activity(self):
        g = recall_graph()
        q = make_query()
        r1 = retrieve(g, q, make_activity(value="a1"))
        r2 = retrieve(g, q, make_activity(value="a2"))
        assert r1.candidates[0].id != r2.candidates[0].id


class TestEnvelopeCoherence:
    def test_result_envelope_preserved(self):
        a = make_activity()
        r = retrieve(recall_graph(), make_query(), a)
        assert r.version == a.version
        assert r.provenance == a.provenance
        assert r.activity == a.id
        for c in r.candidates:
            assert c.version == r.version
            assert c.provenance == r.provenance
        assert r.graph == graph_id("g1")
        assert r.query == query_id("q1")
        assert r.index.graph == r.graph
        assert r.index.graph_version == r.graph_version
        assert r.graph_provenance == recall_graph().provenance
        assert r.candidate_limit == 10
        assert r.total_matches == len(r.candidates)
        for candidate in r.candidates:
            node = recall_graph().node_by_id(candidate.node)
            assert node is not None
            assert candidate.node_provenance == node.provenance
            assert (candidate.entity, candidate.entity_version) == (
                node.entity,
                node.entity_version,
            )

    def test_index_version_audit_counts(self):
        r = retrieve(recall_graph(), make_query(), make_activity())
        # Distinct label tokens across the 4 nodes: lion, inhabits, africa,
        # tiger, asia, african, population, unrelated, astronomy = 9.
        assert r.index.term_count == 9
        assert r.index.node_count == 4
        assert r.index.version == r.version

    def test_activity_uncertainty_is_preserved_across_derived_envelopes(self):
        note = Uncertainty("bounded lexical recall")
        r = retrieve(recall_graph(), make_query(), make_activity(uncertainty=note))
        assert r.uncertainty is note
        assert r.index.uncertainty is note
        assert all(candidate.uncertainty is note for candidate in r.candidates)


class TestNormalizationEdgeCases:
    def test_duplicate_normalized_terms_deduped(self):
        # A query with duplicate terms ("lion", "LION") normalizes to one term;
        # a matching node is scored at full fraction once, with no repeated
        # matched-term entry (regression: duplicate terms inflated the score).
        r = retrieve(
            recall_graph(),
            make_query(terms=("lion", "LION")),
            make_activity(),
        )
        assert len(r.candidates) == 2
        for c in r.candidates:
            assert c.score == pytest.approx(1.0)
            assert c.matched_terms == ("lion",)

    def test_punctuation_term_normalizes_to_token(self):
        # A term like "lion!" normalizes identically to the label token "lion"
        # (terms and labels share the same tokenization), so it matches instead
        # of silently abstaining.
        r = retrieve(
            recall_graph(),
            make_query(terms=("lion!",)),
            make_activity(),
        )
        assert {c.node.value for c in r.candidates} == {"n1", "n3"}
        assert r.candidates[0].matched_terms == ("lion",)

    def test_multi_word_term_is_typed_failure(self):
        # A multi-word term is ambiguous for a single-token query: typed
        # failure, not a silent abstention.
        with pytest.raises(MalformedInputError):
            retrieve(
                recall_graph(),
                make_query(terms=("lion inhabits",)),
                make_activity(),
            )

    def test_punctuation_only_term_is_typed_failure(self):
        with pytest.raises(MalformedInputError):
            retrieve(
                recall_graph(),
                make_query(terms=(":",)),
                make_activity(),
            )


class TestFailureBehavior:
    def test_wrong_graph_type(self):
        with pytest.raises(MalformedInputError):
            retrieve("not a graph", make_query(), make_activity())

    def test_wrong_query_type(self):
        with pytest.raises(MalformedInputError):
            retrieve(recall_graph(), "not a query", make_activity())

    def test_wrong_activity_type(self):
        with pytest.raises(MalformedInputError):
            retrieve(recall_graph(), make_query(), "not an activity")

    def test_shared_provenance_rejected(self):
        # Activity provenance must be distinct from input provenance (audit
        # boundary).
        shared = prov("shared")
        g = recall_graph(provenance=shared)
        a = make_activity(provenance=shared)
        with pytest.raises(MalformedInputError):
            retrieve(g, make_query(), a)

    def test_activity_provenance_shared_with_node_is_rejected(self):
        shared = prov("shared-node")
        g = recall_graph(
            nodes=(node_record("n1", label="lion", provenance=shared),),
            edges=(),
        )
        with pytest.raises(MalformedInputError, match="node provenance"):
            retrieve(g, make_query(terms=("lion",)), make_activity(provenance=shared))

    def test_whitespace_only_term_rejected(self):
        # A term that normalizes to empty is a typed failure, not abstention.
        with pytest.raises(MalformedInputError):
            retrieve(recall_graph(), make_query(terms=("   ",)), make_activity())


class TestAdversarial:
    def test_large_graph_respects_candidate_bound(self):
        # A wide graph matching the query yields many candidates; the requested
        # bound caps the ranking (a resource limit, not an error).
        nodes = tuple(node_record(f"n{i}", label="lion topic") for i in range(50))
        g = make_graph(nodes=nodes)
        r = retrieve(g, make_query(terms=("lion",), max_candidates=20), make_activity())
        assert len(r.candidates) == 20
