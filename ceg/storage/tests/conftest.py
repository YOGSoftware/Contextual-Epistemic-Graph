"""Shared test helpers for the storage module."""

from datetime import datetime, timezone

import pytest
from core import Id, IdKind, ProvenanceRef, Version

from storage import BlobRef, Event, Record, Uncertainty

NOW = datetime(2026, 8, 15, tzinfo=timezone.utc)


def prov(value: str = "p1") -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def ent(value: str) -> Id:
    return Id(IdKind.ENTITY, value)


def source(value: str) -> Id:
    return Id(IdKind.SOURCE, value)


def event_id(value: str) -> Id:
    return Id(IdKind.EVENT, value)


def snapshot_id(value: str) -> Id:
    return Id(IdKind.SNAPSHOT, value)


def make_record(
    value: str,
    version: int = 1,
    provenance: ProvenanceRef | None = None,
    payload: object = "payload",
    timestamp: datetime | None = None,
    uncertainty: Uncertainty | None = None,
) -> Record:
    return Record(
        id=ent(value),
        version=Version(version),
        provenance=provenance or prov(value),
        timestamp=timestamp or NOW,
        payload=payload,
        uncertainty=uncertainty,
    )


def make_event(
    value: str,
    version: int = 1,
    provenance: ProvenanceRef | None = None,
    kind: str = "append",
    payload: object | None = None,
    timestamp: datetime | None = None,
) -> Event:
    return Event(
        id=event_id(value),
        version=Version(version),
        provenance=provenance or prov(value),
        timestamp=timestamp or NOW,
        kind=kind,
        payload=payload,
    )


def make_blob(
    value: str,
    digest: str = "ab" * 32,
    provenance: ProvenanceRef | None = None,
    algorithm: str = "sha256",
    size: int = 10,
    timestamp: datetime | None = None,
) -> BlobRef:
    return BlobRef(
        id=source(value),
        algorithm=algorithm,
        digest=digest,
        size=size,
        provenance=provenance or prov(value),
        timestamp=timestamp or NOW,
    )


@pytest.fixture
def version() -> Version:
    return Version(1, 0, 0)


@pytest.fixture
def provenance() -> ProvenanceRef:
    return prov()


@pytest.fixture
def uncertainty() -> Uncertainty:
    return Uncertainty("not fully settled")
