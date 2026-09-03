"""Bounded non-canonical in-memory implementation of the economics port."""

from __future__ import annotations

from core import (
    AdversarialInputError,
    Id,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .domain import ContributionEvent, MechanismSpec, RewardProposal, SimulationResult
from .ports import EconomicsRecord

__all__ = ["InMemoryEconomicsRepository"]

MAX_RECORDS = 10_000


class InMemoryEconomicsRepository:
    """Exercise append-only semantics without owning durable persistence."""

    def __init__(self, *, capacity: int = MAX_RECORDS) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise MalformedInputError("capacity must be a positive int")
        self._capacity = capacity
        self._histories: dict[Id, list[EconomicsRecord]] = {}
        self._types: dict[Id, type[object]] = {}

    def append(self, record: EconomicsRecord) -> None:
        if not isinstance(
            record, (ContributionEvent, MechanismSpec, RewardProposal, SimulationResult)
        ):
            raise MalformedInputError("record must be an economics record")
        history = self._histories.get(record.id)
        if history is None:
            if self._size() >= self._capacity:
                raise ResourceLimitError("economics repository capacity exceeded")
            self._histories[record.id] = [record]
            self._types[record.id] = type(record)
            return
        if self._types[record.id] is not type(record):
            raise AdversarialInputError(
                "an economics identity cannot be reused across record categories"
            )
        for existing in history:
            if existing.version == record.version:
                if existing == record:
                    return
                raise AdversarialInputError(
                    "conflicting content at an existing economics revision"
                )
        if record.version < history[-1].version:
            raise StaleVersionError("economics revisions must append monotonically")
        if self._size() >= self._capacity:
            raise ResourceLimitError("economics repository capacity exceeded")
        history.append(record)

    def get_exact(self, key: Id, version: Version) -> EconomicsRecord | None:
        self._validate_lookup(key, version)
        return next(
            (
                record
                for record in self._histories.get(key, ())
                if record.version == version
            ),
            None,
        )

    def latest(self, key: Id) -> EconomicsRecord | None:
        if not isinstance(key, Id):
            raise MalformedInputError("latest key must be an Id")
        history = self._histories.get(key, ())
        return history[-1] if history else None

    def history(self, key: Id) -> tuple[EconomicsRecord, ...]:
        if not isinstance(key, Id):
            raise MalformedInputError("history key must be an Id")
        return tuple(self._histories.get(key, ()))

    def _size(self) -> int:
        return sum(len(history) for history in self._histories.values())

    @staticmethod
    def _validate_lookup(key: Id, version: Version) -> None:
        if not isinstance(key, Id):
            raise MalformedInputError("get_exact key must be an Id")
        if not isinstance(version, Version):
            raise MalformedInputError("get_exact version must be a Version")
