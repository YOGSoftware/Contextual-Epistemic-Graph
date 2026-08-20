"""Retrieval Query value-type invariants: construction, malformed, adversarial."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import candidate_id, prov, query_id
from core import (
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from retrieval import Query


def base_query(**kw):
    defaults = {
        "id": query_id("q1"),
        "version": Version(1, 0, 0),
        "provenance": prov("query-q1"),
        "terms": ("lion", "africa"),
        "max_candidates": 10,
    }
    defaults.update(kw)
    return Query(**defaults)


class TestQueryConstruction:
    def test_valid_query(self):
        q = base_query()
        assert q.terms == ("lion", "africa")
        assert q.max_candidates == 10
        assert q.id.kind is IdKind.QUERY

    def test_single_term_valid(self):
        q = base_query(terms=("lion",))
        assert q.terms == ("lion",)

    def test_terms_are_positional_or_keyword(self):
        # kw_only envelope allows positional id/version/provenance.
        q = Query(
            query_id("q1"),
            Version(1, 0, 0),
            prov("query-q1"),
            terms=("a",),
            max_candidates=3,
        )
        assert q.terms == ("a",)


class TestQueryMalformed:
    def test_empty_terms_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(terms=())

    def test_empty_term_string_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(terms=("lion", ""))

    def test_non_str_term_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(terms=("lion", 42))

    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(id=candidate_id("c1"))

    def test_non_positive_max_candidates_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(max_candidates=0)

    def test_bool_max_candidates_rejected(self):
        with pytest.raises(MalformedInputError):
            base_query(max_candidates=True)


class TestQueryAdversarial:
    def test_oversized_term_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_query(terms=("x" * 257,))

    def test_too_many_terms_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_query(terms=tuple(f"t{i}" for i in range(65)))

    def test_oversized_max_candidates_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_query(max_candidates=1001)


class TestQueryImmutability:
    def test_frozen(self):
        q = base_query()
        with pytest.raises(FrozenInstanceError):
            q.max_candidates = 5
