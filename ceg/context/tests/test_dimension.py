"""Context dimension bindings to canonical ontology properties."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import property_record, term_record
from core import MalformedInputError, ResourceLimitError, Version

from context import Definition, Dimension

MAX_VALUE_LENGTH = 1_024


class TestDimension:
    def test_valid_dimension_preserves_vocabulary(self):
        prop = property_record("place", Version(2))
        dimension = Dimension(property=prop, value="jurisdiction A")
        assert dimension.property is prop
        assert dimension.property_id == prop.id
        assert dimension.property.version == Version(2)

    def test_with_definition(self):
        definition = Definition(term_record("frame"), "reference frame")
        dimension = Dimension(
            property=property_record("frame"),
            value="heliocentric",
            definition=definition,
        )
        assert dimension.definition is definition

    def test_property_must_be_ontology_property(self):
        with pytest.raises(MalformedInputError):
            Dimension(property="place", value="v")  # type: ignore[arg-type]

    def test_value_must_be_nonempty_str(self):
        with pytest.raises(MalformedInputError):
            Dimension(property=property_record("place"), value="")
        with pytest.raises(MalformedInputError):
            Dimension(property=property_record("place"), value=42)  # type: ignore[arg-type]

    def test_definition_must_be_definition_or_none(self):
        with pytest.raises(MalformedInputError):
            Dimension(
                property=property_record("place"),
                value="v",
                definition="not-a-definition",  # type: ignore[arg-type]
            )

    def test_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Dimension(
                property=property_record("place"),
                value="x" * (MAX_VALUE_LENGTH + 1),
            )

    def test_immutability(self):
        dimension = Dimension(property=property_record("place"), value="v")
        with pytest.raises(FrozenInstanceError):
            dimension.value = "other"  # type: ignore[misc]
