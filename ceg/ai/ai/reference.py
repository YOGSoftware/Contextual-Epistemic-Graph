"""Bounded non-canonical in-memory implementation of the AI repository port."""

from __future__ import annotations

from core import (
    AdversarialInputError,
    Id,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .domain import AIProposal, CitationTrace, ModelRun, SafetyFinding
from .ports import AIRecord

__all__ = ["InMemoryAIRepository"]

MAX_RECORDS = 10_000


class InMemoryAIRepository:
    """Exercise append-only revision semantics without owning storage."""

    def __init__(self, *, capacity: int = MAX_RECORDS) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise MalformedInputError("capacity must be a positive int")
        self._capacity = capacity
        self._histories: dict[Id, list[AIRecord]] = {}
        self._types: dict[Id, type[object]] = {}

    def append(self, record: AIRecord) -> None:
        if not isinstance(
            record,
            (AIProposal, CitationTrace, ModelRun, SafetyFinding),
        ):
            raise MalformedInputError("record must be an AI record")
        history = self._histories.get(record.id)
        if history is None:
            if self._size() >= self._capacity:
                raise ResourceLimitError("AI repository capacity exceeded")
            self._histories[record.id] = [record]
            self._types[record.id] = type(record)
            return
        if self._types[record.id] is not type(record):
            raise AdversarialInputError(
                "an AI identity cannot be reused across record categories"
            )
        for existing in history:
            if existing.version == record.version:
                if existing == record:
                    return
                raise AdversarialInputError(
                    "conflicting content at an existing AI revision"
                )
        if record.version < history[-1].version:
            raise StaleVersionError("AI revisions must append monotonically")
        if self._size() >= self._capacity:
            raise ResourceLimitError("AI repository capacity exceeded")
        history.append(record)

    def get_exact(self, key: Id, version: Version) -> AIRecord | None:
        self._validate_lookup(key, version)
        return next(
            (
                record
                for record in self._histories.get(key, ())
                if record.version == version
            ),
            None,
        )

    def latest(self, key: Id) -> AIRecord | None:
        if not isinstance(key, Id):
            raise MalformedInputError("latest key must be an Id")
        history = self._histories.get(key, ())
        return history[-1] if history else None

    def history(self, key: Id) -> tuple[AIRecord, ...]:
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
