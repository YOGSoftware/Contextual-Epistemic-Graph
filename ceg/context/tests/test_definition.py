"""Context definition bindings to canonical ontology terms."""

from dataclasses import FrozenInstanceError

import pytest
from conftest import term_record
from core import MalformedInputError, ResourceLimitError

from context import Definition

MAX_TEXT_LENGTH = 1_024


class TestDefinition:
    def test_valid_definition_preserves_term(self):
        term = term_record("place")
        definition = Definition(
            term=term,
            text="the jurisdiction a claim applies in",
        )
        assert definition.term is term
        assert definition.framework is None

    def test_framework_attribution(self):
        definition = Definition(
            term=term_record("legal"),
            text="conduct governed by jurisdiction",
            framework="jurisdiction A",
        )
        assert definition.framework == "jurisdiction A"

    def test_term_must_be_ontology_term(self):
        with pytest.raises(MalformedInputError):
            Definition(term="place", text="body")  # type: ignore[arg-type]

    def test_text_and_framework_validation(self):
        term = term_record("place")
        with pytest.raises(MalformedInputError):
            Definition(term=term, text="")
        with pytest.raises(MalformedInputError):
            Definition(term=term, text=42)  # type: ignore[arg-type]
        with pytest.raises(MalformedInputError):
            Definition(term=term, text="body", framework="")

    def test_resource_limit(self):
        term = term_record("place")
        with pytest.raises(ResourceLimitError):
            Definition(term=term, text="x" * (MAX_TEXT_LENGTH + 1))
        with pytest.raises(ResourceLimitError):
            Definition(
                term=term,
                text="body",
                framework="x" * (MAX_TEXT_LENGTH + 1),
            )

    def test_immutability(self):
        definition = Definition(term=term_record("place"), text="body")
        with pytest.raises(FrozenInstanceError):
            definition.text = "other"  # type: ignore[misc]
