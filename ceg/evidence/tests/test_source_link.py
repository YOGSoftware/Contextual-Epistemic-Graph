"""Value-type invariants for SourceLink."""

import pytest
from conftest import evidence_id, source
from core import MalformedInputError, Version

from evidence import SourceLink


class TestSourceLink:
    def test_direct_link(self):
        item = evidence_id("e1")
        src = source("s1")
        link = SourceLink(item=item, source=src)
        assert link.item == item
        assert link.source == src
        assert link.copies is None

    def test_copy_link(self):
        item = evidence_id("e2")
        src = source("s1")
        copied = evidence_id("e1")
        link = SourceLink(
            item=item,
            source=src,
            copies=copied,
            copies_version=Version(2),
        )
        assert link.copies == copied
        assert link.copies_version == Version(2)

    def test_item_must_be_evidence(self):
        with pytest.raises(MalformedInputError):
            SourceLink(item=source("s1"), source=source("s1"))

    def test_source_must_be_source_kind(self):
        with pytest.raises(MalformedInputError):
            SourceLink(item=evidence_id("e1"), source=evidence_id("e1"))

    def test_copies_must_be_evidence(self):
        with pytest.raises(MalformedInputError):
            SourceLink(item=evidence_id("e1"), source=source("s1"), copies=source("s1"))

    def test_copies_must_be_distinct_from_item(self):
        item = evidence_id("e1")
        with pytest.raises(MalformedInputError):
            SourceLink(item=item, source=source("s1"), copies=item)

    def test_immutable(self):
        link = SourceLink(item=evidence_id("e1"), source=source("s1"))
        with pytest.raises(AttributeError):
            link.source = source("s2")

    def test_copy_version_is_required_and_cannot_exist_without_copy(self):
        with pytest.raises(MalformedInputError, match="must be a Version"):
            SourceLink(
                item=evidence_id("e2"),
                source=source("s1"),
                copies=evidence_id("e1"),
            )
        with pytest.raises(MalformedInputError, match="requires"):
            SourceLink(
                item=evidence_id("e2"),
                source=source("s1"),
                copies_version=Version(1),
            )
