"""Value-type invariants for Uncertainty."""

import pytest
from core import MalformedInputError, ResourceLimitError

from evidence import Uncertainty


class TestUncertainty:
    def test_valid_reason(self):
        u = Uncertainty("chronicle sources disagree")
        assert u.reason == "chronicle sources disagree"
        assert str(u) == "uncertain: chronicle sources disagree"

    def test_non_str_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty(42)

    def test_empty_reason_rejected(self):
        with pytest.raises(MalformedInputError):
            Uncertainty("")

    def test_oversized_reason_rejected(self):
        with pytest.raises(ResourceLimitError):
            Uncertainty("x" * 1025)

    def test_reason_is_immutable(self):
        u = Uncertainty("unresolved")
        with pytest.raises(AttributeError):
            u.reason = "changed"
