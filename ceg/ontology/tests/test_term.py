"""Tests for the Term vocabulary entry."""

import pytest
from conftest import prov, term_id
from core import MalformedInputError, ResourceLimitError, Version

from ontology import Term, TermKind, TermStatus


def make_term(label="lion", **kw):
    base = {
        "id": term_id("t1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "label": label,
    }
    base.update(kw)
    return Term(**base)


class TestTermConstruction:
    def test_valid_term(self):
        t = make_term(definition="a large feline")
        assert t.label == "lion"
        assert t.definition == "a large feline"
        assert t.term_kind is TermKind.TERM
        assert t.status is TermStatus.PROPOSED
        assert t.defined

    def test_empty_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_term(label="")

    def test_non_string_label_rejected(self):
        with pytest.raises(MalformedInputError):
            make_term(label=123)  # type: ignore[arg-type]

    def test_non_string_definition_rejected(self):
        with pytest.raises(MalformedInputError):
            make_term(definition=42)  # type: ignore[arg-type]

    def test_label_and_definition_are_bounded(self):
        with pytest.raises(ResourceLimitError):
            make_term(label="x" * 1_025)
        with pytest.raises(ResourceLimitError):
            make_term(definition="x" * 1_025)

    def test_bad_term_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_term(term_kind="class")  # type: ignore[arg-type]

    def test_bad_status_rejected(self):
        with pytest.raises(MalformedInputError):
            make_term(status="stable")  # type: ignore[arg-type]

    def test_all_term_kinds_constructible(self):
        for kind in TermKind:
            assert make_term(term_kind=kind).term_kind is kind

    def test_all_statuses_constructible(self):
        for status in TermStatus:
            assert make_term(status=status).status is status


class TestTermAbstention:
    def test_undefined_term_is_valid_abstention(self):
        # A term without a definition is a valid placeholder, not an error:
        # "AI is intelligent" is UNDERSPECIFIED until definitions are supplied.
        t = make_term(definition=None)
        assert t.definition is None
        assert not t.defined
        assert t.label == "lion"

    def test_quarantined_status_is_valid(self):
        # Fabricated vocabulary artifacts are quarantined, not deleted.
        t = make_term(status=TermStatus.QUARANTINED)
        assert t.status is TermStatus.QUARANTINED
