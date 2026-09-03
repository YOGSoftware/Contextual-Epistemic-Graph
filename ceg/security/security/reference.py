"""Bounded append-only in-memory reference for the security repository port."""

from __future__ import annotations

from core import (
    AdversarialInputError,
    Id,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .ports import SecurityRecord

__all__ = ["InMemorySecurityRepository"]


class InMemorySecurityRepository:
    def __init__(self, *, max_revisions: int = 10_000) -> None:
        if isinstance(max_revisions, bool) or not isinstance(max_revisions, int):
            raise MalformedInputError("max_revisions must be an int")
        if max_revisions <= 0:
            raise MalformedInputError("max_revisions must be positive")
        self._max_revisions = max_revisions
        self._records: dict[Id, dict[Version, SecurityRecord]] = {}
        self._count = 0

    def append(self, record: SecurityRecord) -> SecurityRecord:
        from .domain import Control, Finding, Incident, RiskAcceptance, Threat

        if not isinstance(record, (Threat, Control, Finding, Incident, RiskAcceptance)):
            raise MalformedInputError("record must be a security record")
        revisions = self._records.setdefault(record.id, {})
        if revisions:
            existing_type = type(next(iter(revisions.values())))
            if type(record) is not existing_type:
                raise AdversarialInputError(
                    "one security identity cannot change record category"
                )
        existing = revisions.get(record.version)
        if existing is not None:
            if existing == record:
                return existing
            raise AdversarialInputError("conflicting content for exact revision")
        if revisions and record.version <= max(revisions):
            raise StaleVersionError("security revision must be newer than latest")
        if self._count >= self._max_revisions:
            raise ResourceLimitError("security repository revision limit reached")
        revisions[record.version] = record
        self._count += 1
        return record

    def exact(self, id: Id, version: Version) -> SecurityRecord | None:
        self._validate_lookup(id, version)
        return self._records.get(id, {}).get(version)

    def latest(self, id: Id) -> SecurityRecord | None:
        if not isinstance(id, Id):
            raise MalformedInputError("id must be an Id")
        revisions = self._records.get(id, {})
        if not revisions:
            return None
        return revisions[max(revisions)]

    def history(self, id: Id) -> tuple[SecurityRecord, ...]:
        if not isinstance(id, Id):
            raise MalformedInputError("id must be an Id")
        revisions = self._records.get(id, {})
        return tuple(revisions[version] for version in sorted(revisions))

    @staticmethod
    def _validate_lookup(id: Id, version: Version) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError("id must be an Id")
        if not isinstance(version, Version):
            raise MalformedInputError("version must be a Version")
