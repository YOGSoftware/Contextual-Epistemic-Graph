"""Node value-type invariants: construction, malformed/adversarial, immutability."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import node_id, prov, result_id
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from graph import Node


class TestNodeConstruction:
    def test_valid_node(self):
        n = Node(
            id=node_id("n1"),
            version=Version(1),
            provenance=prov(),
            label="claim node",
        )
        assert n.id.kind is IdKind.NODE
        assert n.label == "claim node"
        assert n.entity is None

    def test_node_may_reference_domain_object(self):
        n = Node(
            id=node_id("n1"),
            version=Version(1),
            provenance=prov(),
            label="claim node",
            entity=Id(IdKind.CLAIM, "c1"),
            entity_version=Version(3),
        )
        assert n.entity == Id(IdKind.CLAIM, "c1")
        assert n.entity_version == Version(3)

    def test_immutable(self):
        n = Node(id=node_id("n1"), version=Version(1), provenance=prov(), label="x")
        with pytest.raises(FrozenInstanceError):
            n.label = "changed"  # type: ignore[misc]


class TestNodeValidation:
    def test_wrong_id_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            Node(id=result_id("r1"), version=Version(1), provenance=prov(), label="x")

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            Node(id=node_id("n1"), version=Version(1), provenance=prov(), label="")

    def test_non_string_label_rejected(self):
        with pytest.raises(MalformedInputError):
            Node(id=node_id("n1"), version=Version(1), provenance=prov(), label=7)  # type: ignore[arg-type]

    def test_overlong_label_is_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=prov(),
                label="x" * 2048,
            )

    def test_non_id_entity_rejected(self):
        with pytest.raises(MalformedInputError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=prov(),
                label="x",
                entity="claim",  # type: ignore[arg-type]
            )

    def test_entity_and_version_must_be_present_together(self):
        with pytest.raises(MalformedInputError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=prov(),
                label="x",
                entity=Id(IdKind.CLAIM, "c1"),
            )
        with pytest.raises(MalformedInputError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=prov(),
                label="x",
                entity_version=Version(1),
            )

    def test_missing_provenance_is_typed_failure(self):
        with pytest.raises(MissingProvenanceError):
            Node(
                id=node_id("n1"),
                version=Version(1),
                provenance=None,  # type: ignore[arg-type]
                label="x",
            )


class TestNodeSecurity:
    def test_injection_strings_are_just_values(self):
        # untrusted text is treated as a value, never executed
        n = Node(
            id=node_id("n1"),
            version=Version(1),
            provenance=prov(),
            label="__import__('os').system('x')",
        )
        assert n.label == "__import__('os').system('x')"
