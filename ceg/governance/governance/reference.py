"""Bounded non-canonical in-memory governance repository."""

from __future__ import annotations

from core import (
    AdversarialInputError,
    Id,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .domain import AppealRoute, Decision, PolicyVersion, Proposal, VoteRecord
from .ports import GovernanceRecord

__all__ = ["InMemoryGovernanceRepository"]

MAX_RECORDS = 10_000


class InMemoryGovernanceRepository:
    def __init__(self, *, capacity: int = MAX_RECORDS) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise MalformedInputError("capacity must be a positive int")
        self._capacity = capacity
        self._histories: dict[Id, list[GovernanceRecord]] = {}
        self._types: dict[Id, type[object]] = {}

    def append(self, record: GovernanceRecord) -> None:
        if not isinstance(
            record, (PolicyVersion, Proposal, VoteRecord, Decision, AppealRoute)
        ):
            raise MalformedInputError("record must be a governance record")
        history = self._histories.get(record.id)
        if history is None:
            self._check_capacity()
            self._histories[record.id] = [record]
            self._types[record.id] = type(record)
            return
        if self._types[record.id] is not type(record):
            raise AdversarialInputError(
                "a governance identity cannot be reused across record categories"
            )
        for existing in history:
            if existing.version == record.version:
                if existing == record:
                    return
                raise AdversarialInputError(
                    "conflicting content at an existing governance revision"
                )
        if record.version < history[-1].version:
            raise StaleVersionError("governance revisions must append monotonically")
        self._check_capacity()
        history.append(record)

    def get_exact(self, key: Id, version: Version) -> GovernanceRecord | None:
        if not isinstance(key, Id):
            raise MalformedInputError("get_exact key must be an Id")
        if not isinstance(version, Version):
            raise MalformedInputError("get_exact version must be a Version")
        return next(
            (
                record
                for record in self._histories.get(key, ())
                if record.version == version
            ),
            None,
        )

    def latest(self, key: Id) -> GovernanceRecord | None:
        if not isinstance(key, Id):
            raise MalformedInputError("latest key must be an Id")
        history = self._histories.get(key, ())
        return history[-1] if history else None

    def history(self, key: Id) -> tuple[GovernanceRecord, ...]:
        if not isinstance(key, Id):
            raise MalformedInputError("history key must be an Id")
        return tuple(self._histories.get(key, ()))

    def _check_capacity(self) -> None:
        if sum(len(history) for history in self._histories.values()) >= self._capacity:
            raise ResourceLimitError("governance repository capacity exceeded")
