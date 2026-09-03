"""Retrieval Candidate value-type invariants: construction, malformed, adversarial."""

import pytest
from conftest import candidate_id, node_id, prov, query_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from retrieval import Candidate


def base_candidate(**kw):
    defaults = {
        "id": candidate_id("c1"),
        "version": Version(1, 0, 0),
        "provenance": prov("cand-c1"),
        "node": node_id("n1"),
        "node_version": Version(1),
        "node_provenance": prov("node-n1"),
        "score": 0.5,
        "matched_terms": ("lion",),
    }
    defaults.update(kw)
    return Candidate(**defaults)


class TestCandidateConstruction:
    def test_valid_candidate(self):
        c = base_candidate()
        assert c.node == node_id("n1")
        assert c.node_version == Version(1)
        assert c.node_provenance == prov("node-n1")
        assert c.score == 0.5
        assert c.matched_terms == ("lion",)

    def test_full_score_valid(self):
        c = base_candidate(score=1.0)
        assert c.score == 1.0

    def test_zero_score_rejected_for_recalled_candidate(self):
        with pytest.raises(MalformedInputError):
            base_candidate(score=0.0)


class TestCandidateMalformed:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(id=query_id("q1"))

    def test_wrong_node_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(node=Id(IdKind.GRAPH, "g1"))

    def test_non_version_node_version_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(node_version=3)

    def test_non_provenance_node_provenance_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(node_provenance="node-source")

    def test_entity_identity_and_version_must_be_paired(self):
        with pytest.raises(MalformedInputError, match="supplied together"):
            base_candidate(entity=Id(IdKind.CLAIM, "claim"))
        with pytest.raises(MalformedInputError, match="supplied together"):
            base_candidate(entity_version=Version(1))

    def test_score_out_of_range_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(score=1.5)

    def test_score_as_int_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(score=1)

    def test_empty_matched_terms_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(matched_terms=())

    def test_empty_matched_term_rejected(self):
        with pytest.raises(MalformedInputError):
            base_candidate(matched_terms=("",))

    @pytest.mark.parametrize(
        "matched_terms",
        [("lion", "lion"), ("tiger", "lion"), ("Lion",), ("lion!",)],
    )
    def test_noncanonical_matched_terms_rejected(self, matched_terms):
        with pytest.raises(MalformedInputError):
            base_candidate(matched_terms=matched_terms)

    def test_missing_provenance_rejected(self):
        with pytest.raises(MissingProvenanceError):
            base_candidate(provenance=None)


class TestCandidateAdversarial:
    def test_oversized_term_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_candidate(matched_terms=("x" * 257,))

    def test_too_many_matched_terms_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_candidate(matched_terms=tuple(f"t{i}" for i in range(65)))
