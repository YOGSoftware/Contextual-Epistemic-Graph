"""Query value-type invariants: construction, bounds, malformed/adversarial."""

import pytest
from conftest import node_id, prov, query_id, result_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from graph import Query


class TestQueryConstruction:
    def test_valid_query(self):
        q = Query(
            id=query_id("q1"),
            version=Version(1),
            provenance=prov(),
            start=node_id("n1"),
            max_depth=3,
        )
        assert q.start == node_id("n1")
        assert q.max_depth == 3

    def test_zero_depth_is_valid(self):
        q = Query(
            id=query_id("q1"),
            version=Version(1),
            provenance=prov(),
            start=node_id("n1"),
            max_depth=0,
        )
        assert q.max_depth == 0


class TestQueryValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            Query(
                id=result_id("r1"),
                version=Version(1),
                provenance=prov(),
                start=node_id("n1"),
                max_depth=1,
            )

    def test_start_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            Query(
                id=query_id("q1"),
                version=Version(1),
                provenance=prov(),
                start=Id(IdKind.CLAIM, "c1"),
                max_depth=1,
            )

    def test_bool_max_depth_rejected(self):
        # bool is an int subclass; adversarial input must be rejected
        with pytest.raises(MalformedInputError):
            Query(
                id=query_id("q1"),
                version=Version(1),
                provenance=prov(),
                start=node_id("n1"),
                max_depth=True,  # type: ignore[arg-type]
            )

    def test_negative_max_depth_rejected(self):
        with pytest.raises(MalformedInputError):
            Query(
                id=query_id("q1"),
                version=Version(1),
                provenance=prov(),
                start=node_id("n1"),
                max_depth=-1,
            )

    def test_overlong_max_depth_is_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Query(
                id=query_id("q1"),
                version=Version(1),
                provenance=prov(),
                start=node_id("n1"),
                max_depth=100,
            )

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Query(
                id=query_id("q1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                start=node_id("n1"),
                max_depth=1,
            )
