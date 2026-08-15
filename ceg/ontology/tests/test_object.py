"""Tests for the shared ontology envelope (identity/version/provenance/uncertainty)."""

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest
from conftest import ent, prov, term_id
from core import (
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from ontology import Term, Uncertainty


def make_term(**kw):
    base = {
        "id": term_id("t1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "label": "lion",
    }
    base.update(kw)
    return Term(**base)


class TestEnvelopeInvariants:
    def test_result_carries_identity_version_provenance_time(self):
        t = make_term()
        assert t.id == term_id("t1")
        assert t.version == Version(1, 0, 0)
        assert isinstance(t.provenance, ProvenanceRef)
        assert t.timestamp is not None

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Term(
                id=term_id("t1"),
                version=Version(1, 0, 0),
                provenance=None,  # type: ignore[arg-type]
                label="lion",
            )

    def test_wrong_provenance_type_is_malformed(self):
        with pytest.raises(MalformedInputError):
            Term(
                id=term_id("t1"),
                version=Version(1, 0, 0),
                provenance=ent("not_a_prov"),  # type: ignore[arg-type]
                label="lion",
            )

    def test_non_id_identity_is_malformed(self):
        with pytest.raises(MalformedInputError):
            Term(
                id="t1",  # type: ignore[arg-type]
                version=Version(1, 0, 0),
                provenance=prov(),
                label="lion",
            )

    def test_non_version_is_malformed(self):
        with pytest.raises(MalformedInputError):
            Term(
                id=term_id("t1"),
                version="1.0",  # type: ignore[arg-type]
                provenance=prov(),
                label="lion",
            )

    def test_uncertainty_must_be_uncertainty_or_none(self):
        with pytest.raises(MalformedInputError):
            make_term(uncertainty="maybe")  # type: ignore[arg-type]

    def test_uncertainty_note_is_optional_and_valid(self):
        t = make_term(uncertainty=Uncertainty("definition draft"))
        assert t.uncertainty is not None
        assert t.uncertainty.reason == "definition draft"
        assert str(t.uncertainty) == "uncertain: definition draft"

    def test_identity_is_hashable_and_equal(self):
        ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
        a = make_term(timestamp=ts)
        b = make_term(timestamp=ts)
        assert a == b
        assert hash(a) == hash(b)

    def test_frozen_immutable(self):
        t = make_term()
        with pytest.raises(FrozenInstanceError):
            t.label = "changed"  # type: ignore[misc]


class TestUncertainty:
    def test_empty_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty("")

    def test_non_string_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty(123)  # type: ignore[arg-type]

    def test_reason_is_bounded(self):
        with pytest.raises(ResourceLimitError):
            Uncertainty("x" * 1_025)
