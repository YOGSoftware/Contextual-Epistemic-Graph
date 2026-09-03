from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest
from core import Id, IdKind, ProvenanceRef, Version

from api import APIAction, Field, JSONObject, Principal, ResourceRevision

NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)
V2 = Version(2)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def revision(value: str = "claim", version: Version = V1) -> ResourceRevision:
    return ResourceRevision(
        Id(IdKind.CLAIM, value),
        version,
        provenance(f"{value}-source"),
    )


@dataclass(frozen=True)
class FakeResource:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime


@pytest.fixture
def resource() -> FakeResource:
    return FakeResource(
        Id(IdKind.CLAIM, "external-claim"),
        Version(4),
        provenance("claim-source"),
        NOW,
    )


@pytest.fixture
def fields() -> JSONObject:
    return JSONObject(
        (
            Field("proposition", "A scoped claim"),
            Field("status", "submitted"),
        )
    )


@pytest.fixture
def principal() -> Principal:
    return Principal("client:alice", ("claims:read", "claims:write"))


class Authority:
    def __init__(self, allowed: bool = True) -> None:
        self.allowed = allowed

    def allows(
        self,
        principal: Principal,
        action: APIAction,
        resource: Id | None,
    ) -> bool:
        del principal, action, resource
        return self.allowed
