"""Tests for Class and Property vocabulary entries."""

import pytest
from conftest import class_id, property_id, prov
from core import MalformedInputError, ResourceLimitError, Version

from ontology import Class, ClassStatus, Property, PropertyKind, PropertyStatus


def make_class(label="Mammal", **kw):
    base = {
        "id": class_id("c1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "label": label,
    }
    base.update(kw)
    return Class(**base)


def make_property(label="has_age", **kw):
    base = {
        "id": property_id("p1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "label": label,
    }
    base.update(kw)
    return Property(**base)


class TestClass:
    def test_valid_class(self):
        c = make_class(definition="warm-blooded vertebrate")
        assert c.label == "Mammal"
        assert c.definition == "warm-blooded vertebrate"
        assert c.status is ClassStatus.PROPOSED

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_class(label="")

    def test_text_is_bounded(self):
        with pytest.raises(ResourceLimitError):
            make_class(label="x" * 1_025)
        with pytest.raises(ResourceLimitError):
            make_class(definition="x" * 1_025)

    def test_undefined_class_is_valid(self):
        c = make_class(definition=None)
        assert c.definition is None

    def test_quarantined_class_valid(self):
        assert (
            make_class(status=ClassStatus.QUARANTINED).status is ClassStatus.QUARANTINED
        )

    def test_class_is_not_graph_structure(self):
        # Class carries only vocabulary/definition; subclass edges belong to graph.
        c = make_class()
        assert not hasattr(c, "superclasses")


class TestProperty:
    def test_valid_property(self):
        p = make_property(property_kind=PropertyKind.DATATYPE)
        assert p.label == "has_age"
        assert p.property_kind is PropertyKind.DATATYPE
        assert p.status is PropertyStatus.PROPOSED

    def test_all_property_kinds(self):
        for kind in PropertyKind:
            assert make_property(property_kind=kind).property_kind is kind

    def test_bad_property_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_property(property_kind="object")  # type: ignore[arg-type]

    def test_text_is_bounded(self):
        with pytest.raises(ResourceLimitError):
            make_property(label="x" * 1_025)
        with pytest.raises(ResourceLimitError):
            make_property(definition="x" * 1_025)

    def test_quarantined_property_valid(self):
        assert (
            make_property(status=PropertyStatus.QUARANTINED).status
            is PropertyStatus.QUARANTINED
        )
