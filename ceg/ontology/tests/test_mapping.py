"""Tests for the Mapping (vocabulary alignment) value type."""

import pytest
from conftest import mapping_id, prov, term_id
from core import MalformedInputError, Version

from ontology import Mapping, MappingKind, MappingStatus


def make_mapping(source="t1", target="t2", kind=MappingKind.EQUIVALENT, **kw):
    base = {
        "id": mapping_id("m1"),
        "version": Version(1, 0, 0),
        "provenance": prov(),
        "source": term_id(source) if isinstance(source, str) else source,
        "target": term_id(target) if isinstance(target, str) else target,
        "kind": kind,
    }
    base.update(kw)
    return Mapping(**base)


class TestMappingConstruction:
    def test_valid_mapping(self):
        m = make_mapping()
        assert m.source == term_id("t1")
        assert m.target == term_id("t2")
        assert m.kind is MappingKind.EQUIVALENT
        assert m.status is MappingStatus.PROPOSED

    def test_all_kinds_constructible(self):
        for kind in MappingKind:
            assert make_mapping(kind=kind).kind is kind

    def test_all_statuses_constructible(self):
        for status in MappingStatus:
            assert make_mapping(status=status).status is status

    def test_identity_source_must_be_id(self):
        with pytest.raises(MalformedInputError):
            make_mapping(source=123)  # type: ignore[arg-type]

    def test_self_mapping_rejected(self):
        # A mapping must relate distinct vocabulary entries.
        with pytest.raises(MalformedInputError):
            make_mapping(source="t1", target="t1")

    def test_bad_kind_rejected(self):
        with pytest.raises(MalformedInputError):
            make_mapping(kind="same_as")  # type: ignore[arg-type]

    def test_bad_status_rejected(self):
        with pytest.raises(MalformedInputError):
            make_mapping(status="accepted")  # type: ignore[arg-type]


class TestMappingAbstentionAndSecurity:
    def test_unknown_kind_is_valid_abstention(self):
        # When a relationship cannot be determined, UNKNOWN is a valid result,
        # not an error ("unknown is valid").
        m = make_mapping(kind=MappingKind.UNKNOWN)
        assert m.kind is MappingKind.UNKNOWN

    def test_quarantined_status_for_fabricated_mapping(self):
        # A fabricated/hostile mapping is quarantined, not deleted.
        m = make_mapping(status=MappingStatus.QUARANTINED)
        assert m.status is MappingStatus.QUARANTINED
