"""Non-canonical in-memory reference for the validation repository port."""

from __future__ import annotations

from core import (
    AdversarialInputError,
    Id,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .domain import Appeal, Assignment, Outcome, Review, Submission
from .ports import ValidationRecord

__all__ = ["InMemoryValidationRepository"]

MAX_RECORDS = 10_000


class InMemoryValidationRepository:
    """Exercise append/history semantics without choosing durable storage."""

    def __init__(self, *, capacity: int = MAX_RECORDS) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1:
            raise MalformedInputError("capacity must be a positive int")
        self._capacity = capacity
        self._histories: dict[Id, list[ValidationRecord]] = {}
        self._types: dict[Id, type[object]] = {}

    def append(self, record: ValidationRecord) -> None:
        if not isinstance(record, (Submission, Assignment, Review, Outcome, Appeal)):
            raise MalformedInputError("record must be a validation record")
        history = self._histories.get(record.id)
        if history is None:
            if self._size() >= self._capacity:
                raise ResourceLimitError("validation repository capacity exceeded")
            self._histories[record.id] = [record]
            self._types[record.id] = type(record)
            return
        if self._types[record.id] is not type(record):
            raise AdversarialInputError(
                "a validation identity cannot be reused across record categories"
            )
        for existing in history:
            if existing.version == record.version:
                if existing == record:
                    return
                raise AdversarialInputError(
                    "conflicting content at an existing validation revision"
                )
        if record.version < history[-1].version:
            raise StaleVersionError("validation revisions must append monotonically")
        if self._size() >= self._capacity:
            raise ResourceLimitError("validation repository capacity exceeded")
        history.append(record)

    def get_exact(self, key: Id, version: Version) -> ValidationRecord | None:
        self._validate_lookup(key, version)
        for record in self._histories.get(key, ()):
            if record.version == version:
                return record
        return None

    def latest(self, key: Id) -> ValidationRecord | None:
        if not isinstance(key, Id):
            raise MalformedInputError("latest key must be an Id")
        history = self._histories.get(key, ())
        return history[-1] if history else None

    def history(self, key: Id) -> tuple[ValidationRecord, ...]:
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
