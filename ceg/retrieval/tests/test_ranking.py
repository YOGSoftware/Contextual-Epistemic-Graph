"""Retrieval Ranking value-type invariants: construction, ordering, malformed, adversarial."""

import pytest
from conftest import (
    activity_id,
    candidate_id,
    graph_id,
    index_id,
    node_id,
    prov,
    query_id,
    ranking_id,
)
from core import (
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from retrieval import Candidate, IndexVersion, Ranking


def index_record(
    value: str = "ix1",
    graph_value: str = "g1",
    graph_version: Version | None = None,
) -> IndexVersion:
    return IndexVersion(
        id=index_id(value),
        version=Version(1, 0, 0),
        provenance=prov("rank-r1"),
        graph=graph_id(graph_value),
        graph_version=graph_version or Version(1),
        term_count=2,
        node_count=2,
    )


def candidate(
    value: str,
    node: str,
    score: float,
    matched: tuple[str, ...] = ("lion",),
) -> Candidate:
    return Candidate(
        id=candidate_id(value),
        version=Version(1, 0, 0),
        provenance=prov("rank-r1"),
        node=node_id(node),
        node_version=Version(1),
        node_provenance=prov(f"node-{node}"),
        score=score,
        matched_terms=matched,
    )


def base_ranking(*cands, **kw):
    defaults = {
        "id": ranking_id("r1"),
        "version": Version(1, 0, 0),
        "provenance": prov("rank-r1"),
        "query": query_id("q1"),
        "query_version": Version(1, 0, 0),
        "graph": graph_id("g1"),
        "graph_version": Version(1),
        "graph_provenance": prov("graph-g1"),
        "index": index_record(),
        "candidates": cands,
        "candidate_limit": 10,
        "total_matches": len(cands),
        "activity": activity_id("a1"),
        "method": "lexical-recall-v1",
    }
    defaults.update(kw)
    return Ranking(**defaults)


class TestRankingConstruction:
    def test_valid_empty_ranking(self):
        r = base_ranking()
        assert r.candidates == ()
        assert r.query == query_id("q1")
        assert r.graph == graph_id("g1")
        assert r.method == "lexical-recall-v1"

    def test_valid_ordered_ranking(self):
        r = base_ranking(
            candidate("c1", "n1", 1.0),
            candidate("c2", "n2", 0.5),
        )
        assert [c.score for c in r.candidates] == [1.0, 0.5]

    def test_tiebreak_by_node_value(self):
        # Equal scores order by node Id value ascending; canonical construction
        # is accepted and preserved.
        r = base_ranking(
            candidate("c1", "n1", 1.0),
            candidate("c2", "n2", 1.0),
        )
        assert [c.node.value for c in r.candidates] == ["n1", "n2"]


class TestRankingMalformed:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(id=candidate_id("c1"))

    def test_wrong_query_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(query=graph_id("g1"))

    def test_wrong_graph_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(graph=query_id("q1"))

    def test_index_mismatch_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(index=index_record("other", graph_value="g2"))

    def test_index_envelope_mismatch_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(
                index=IndexVersion(
                    id=index_id("ix-other-envelope"),
                    version=Version(2),
                    provenance=prov("other-envelope"),
                    graph=graph_id("g1"),
                    graph_version=Version(1),
                    term_count=2,
                    node_count=2,
                )
            )

    def test_candidate_envelope_mismatch_rejected(self):
        mismatched = Candidate(
            id=candidate_id("c-other-envelope"),
            version=Version(2),
            provenance=prov("other-envelope"),
            node=node_id("n1"),
            node_version=Version(1),
            node_provenance=prov("node-n1"),
            score=1.0,
            matched_terms=("lion",),
        )
        with pytest.raises(MalformedInputError):
            base_ranking(mismatched)

    def test_wrong_activity_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(activity=query_id("q1"))

    def test_empty_method_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(method="")

    def test_duplicate_candidate_ids_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(candidate("c1", "n1", 1.0), candidate("c1", "n2", 0.5))

    def test_duplicate_node_ids_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(candidate("c1", "n1", 1.0), candidate("c2", "n1", 0.5))

    def test_unsorted_candidates_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(
                candidate("c1", "n1", 0.5),
                candidate("c2", "n2", 1.0),
            )

    def test_non_tuple_candidates_rejected(self):
        with pytest.raises(MalformedInputError):
            base_ranking(candidates=candidate("c1", "n1", 1.0))

    def test_candidate_limit_and_total_matches_are_coherent(self):
        item = candidate("c1", "n1", 1.0)
        with pytest.raises(MalformedInputError, match="candidate_limit"):
            base_ranking(item, candidate_limit=0)
        with pytest.raises(MalformedInputError, match="exceed"):
            base_ranking(
                item,
                candidate_limit=1,
                candidates=(item, candidate("c2", "n2", 0.5)),
                total_matches=2,
            )
        with pytest.raises(MalformedInputError, match="total_matches"):
            base_ranking(item, total_matches=0)

    def test_truncation_is_derived_from_total_matches(self):
        item = candidate("c1", "n1", 1.0)
        assert base_ranking(item, total_matches=2).truncated
        assert not base_ranking(item).truncated

    def test_missing_provenance_rejected(self):
        with pytest.raises(MissingProvenanceError):
            base_ranking(provenance=None)


class TestRankingAdversarial:
    def test_oversized_method_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_ranking(method="x" * 257)

    def test_too_many_candidates_rejected(self):
        cands = tuple(candidate(f"c{i}", f"n{i}", 1.0) for i in range(1001))
        with pytest.raises(ResourceLimitError):
            base_ranking(*cands)
