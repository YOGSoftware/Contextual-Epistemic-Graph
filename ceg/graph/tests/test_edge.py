"""Edge value-type invariants: construction, malformed/adversarial, immutability."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import edge_id, node_id, prov, result_id, term_record
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    Version,
)
from ontology import Term

from graph import Edge


def make_edge(**kw):
    defaults = {
        "id": edge_id("e1"),
        "version": Version(1),
        "provenance": prov(),
        "source": node_id("n1"),
        "target": node_id("n2"),
        "relation": term_record("depends"),
    }
    defaults.update(kw)
    return Edge(**defaults)


class TestEdgeConstruction:
    def test_valid_edge(self):
        e = make_edge()
        assert e.id.kind is IdKind.EDGE
        assert e.source == node_id("n1")
        assert e.target == node_id("n2")
        assert isinstance(e.relation, Term)
        assert e.derivation is None

    def test_derivation_and_label(self):
        derivation = Id(IdKind.DERIVATION, "induced")
        e = make_edge(
            derivation=derivation,
            derivation_version=Version(2),
            label="support edge",
        )
        assert e.derivation == derivation
        assert e.derivation_version == Version(2)
        assert e.label == "support edge"

    def test_immutable(self):
        e = make_edge()
        with pytest.raises(FrozenInstanceError):
            e.source = node_id("n3")  # type: ignore[misc]


class TestEdgeValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_edge(id=result_id("r1"))

    def test_source_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            make_edge(source=Id(IdKind.CLAIM, "c1"))

    def test_target_must_be_node_kind(self):
        with pytest.raises(MalformedInputError):
            make_edge(target=Id(IdKind.CLAIM, "c1"))

    def test_self_loop_rejected(self):
        with pytest.raises(MalformedInputError):
            make_edge(target=node_id("n1"))

    def test_relation_must_be_ontology_term(self):
        # edge types are ontology terms, never free strings
        with pytest.raises(MalformedInputError):
            make_edge(relation="depends")  # type: ignore[arg-type]

    def test_derivation_must_be_canonical_kind(self):
        with pytest.raises(MalformedInputError):
            make_edge(derivation=Id(IdKind.CLAIM, "c1"), derivation_version=Version(1))

    def test_derivation_and_version_must_be_present_together(self):
        with pytest.raises(MalformedInputError):
            make_edge(derivation=Id(IdKind.DERIVATION, "d1"))
        with pytest.raises(MalformedInputError):
            make_edge(derivation_version=Version(1))

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_edge(label="")

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            make_edge(provenance=None)  # type: ignore[arg-type]


class TestEdgeSecurity:
    def test_injection_strings_are_just_values(self):
        # untrusted text is treated as a value, never executed
        e = make_edge(label="__import__('os').system('x')")
        assert e.label == "__import__('os').system('x')"
