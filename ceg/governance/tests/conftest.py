from __future__ import annotations

import pytest

from .builders import Lineage


@pytest.fixture
def lineage() -> Lineage:
    return Lineage.create()
