"""Retrieval IndexVersion value-type invariants: construction, malformed, adversarial."""

import pytest
from conftest import graph_id, index_id, prov, query_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from retrieval import IndexVersion


def base_index(**kw):
    defaults = {
        "id": index_id("ix1"),
        "version": Version(1, 0, 0),
        "provenance": prov("index-ix1"),
        "graph": graph_id("g1"),
        "graph_version": Version(1),
        "term_count": 2,
        "node_count": 3,
    }
    defaults.update(kw)
    return IndexVersion(**defaults)


class TestIndexConstruction:
    def test_valid_index(self):
        ix = base_index()
        assert ix.graph == graph_id("g1")
        assert ix.graph_version == Version(1)
        assert ix.term_count == 2
        assert ix.node_count == 3

    def test_zero_counts_valid(self):
        ix = base_index(term_count=0, node_count=0)
        assert ix.term_count == 0


class TestIndexMalformed:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_index(id=query_id("q1"))

    def test_wrong_graph_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            base_index(graph=Id(IdKind.NODE, "n1"))

    def test_non_version_graph_version_rejected(self):
        with pytest.raises(MalformedInputError):
            base_index(graph_version=2)

    def test_negative_counts_rejected(self):
        with pytest.raises(MalformedInputError):
            base_index(term_count=-1)

    def test_bool_counts_rejected(self):
        with pytest.raises(MalformedInputError):
            base_index(node_count=True)


class TestIndexAdversarial:
    def test_oversized_term_count_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_index(term_count=1025)

    def test_oversized_node_count_rejected(self):
        with pytest.raises(ResourceLimitError):
            base_index(node_count=4097)
