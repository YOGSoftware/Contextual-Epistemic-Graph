"""Uncertainty value-type invariants.

Covers normal construction and malformed/adversarial/resource-limit input for
the explicit uncertainty note carried by context records and results.
"""

from dataclasses import FrozenInstanceError

import pytest
from core import MalformedInputError, ResourceLimitError

from context import Uncertainty

MAX_REASON_LENGTH = 1_024


class TestUncertainty:
    def test_valid_uncertainty(self):
        u = Uncertainty("partly unresolved")
        assert u.reason == "partly unresolved"
        assert str(u) == "uncertain: partly unresolved"

    def test_reason_must_be_nonempty_str(self):
        with pytest.raises(MalformedInputError):
            Uncertainty("")
        with pytest.raises(MalformedInputError):
            Uncertainty(42)  # type: ignore[arg-type]

    def test_reason_length_bound(self):
        with pytest.raises(ResourceLimitError):
            Uncertainty("x" * (MAX_REASON_LENGTH + 1))

    def test_reason_at_max_length_is_valid(self):
        u = Uncertainty("x" * MAX_REASON_LENGTH)
        assert len(u.reason) == MAX_REASON_LENGTH

    def test_immutability(self):
        u = Uncertainty("reason")
        with pytest.raises(FrozenInstanceError):
            u.reason = "other"  # type: ignore[misc]
