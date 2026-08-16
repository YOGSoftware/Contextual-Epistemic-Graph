"""Uncertainty value-type invariants."""

from dataclasses import FrozenInstanceError

import pytest
from core import MalformedInputError, ResourceLimitError

from graph import Uncertainty


class TestUncertainty:
    def test_valid_reason(self):
        u = Uncertainty("a differing axis lacks a definition")
        assert u.reason == "a differing axis lacks a definition"
        assert "uncertain" in str(u)

    def test_empty_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty("")

    def test_non_string_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty(7)  # type: ignore[arg-type]

    def test_overlong_reason_is_resource_limit(self):
        with pytest.raises(ResourceLimitError):
            Uncertainty("x" * 2048)

    def test_immutable(self):
        u = Uncertainty("reason")
        with pytest.raises(FrozenInstanceError):
            u.reason = "changed"  # type: ignore[misc]
