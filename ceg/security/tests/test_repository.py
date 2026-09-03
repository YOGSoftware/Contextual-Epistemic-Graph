from __future__ import annotations

from dataclasses import replace

import pytest
from core import AdversarialInputError, StaleVersionError

from security import InMemorySecurityRepository, Threat

from .conftest import V1, V2


def test_repository_preserves_exact_latest_and_history(threat: Threat) -> None:
    repository = InMemorySecurityRepository()
    later = replace(threat, version=V2)
    assert repository.append(threat) is threat
    assert repository.append(threat) is threat
    repository.append(later)
    assert repository.exact(threat.id, V1) == threat
    assert repository.latest(threat.id) == later
    assert repository.history(threat.id) == (threat, later)


def test_repository_rejects_tampered_replay(threat: Threat) -> None:
    repository = InMemorySecurityRepository()
    repository.append(threat)
    with pytest.raises(AdversarialInputError, match="conflicting"):
        repository.append(replace(threat, title="Tampered replay"))


def test_repository_rejects_stale_revision(threat: Threat) -> None:
    repository = InMemorySecurityRepository()
    repository.append(replace(threat, version=V2))
    with pytest.raises(StaleVersionError):
        repository.append(threat)
