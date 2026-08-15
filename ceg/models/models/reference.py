"""Reference in-memory implementation of the models store port.

This adapter exists only as a deterministic executable contract for tests and
examples. Production persistence belongs to ``storage``. Records are keyed by
canonical identity and version: a later version never overwrites history,
exact replays are idempotent, conflicting content at the same identity/version
is rejected as tampering, and stale appends fail explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, TypeVar, cast

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .assumption import Assumption
from .model import Model
from .theory import Theory

__all__ = ["InMemoryModelStore"]

MAX_RECORDS = 100_000
R = TypeVar("R", Assumption, Model)


def _content_key(record: Any) -> tuple[object, ...]:
    """Record content identity, excluding its automatically generated time."""
    return tuple(
        getattr(record, item.name)
        for item in fields(record)
        if item.name != "timestamp"
    )


@dataclass
class InMemoryModelStore:
    """Append-only, version-aware reference store for model records."""

    _assumptions: dict[tuple[Id, Version], Assumption] = field(default_factory=dict)
    _models: dict[tuple[Id, Version], Model] = field(default_factory=dict)
    _count: int = 0

    def _guard_capacity(self) -> None:
        if self._count >= MAX_RECORDS:
            raise ResourceLimitError(f"model store exceeds {MAX_RECORDS} records")

    @staticmethod
    def _latest_for(table: dict[tuple[Id, Version], R], id: Id) -> R | None:
        matches = [
            record for (record_id, _), record in table.items() if record_id == id
        ]
        return max(matches, key=lambda record: record.version) if matches else None

    def _append(self, table: dict[tuple[Id, Version], R], record: R) -> R:
        key = (record.id, record.version)
        prior = table.get(key)
        if prior is not None:
            if type(prior) is type(record) and _content_key(prior) == _content_key(
                record
            ):
                return prior
            raise AdversarialInputError(
                "immutable model identity/version reused with different content: "
                f"{record.id}@{record.version}"
            )
        latest = self._latest_for(table, record.id)
        if latest is not None and type(latest) is not type(record):
            raise AdversarialInputError(
                f"model identity changed record category: {record.id}"
            )
        if latest is not None and record.version < latest.version:
            raise StaleVersionError(
                f"cannot append stale version {record.version} after "
                f"{latest.version} for {record.id}"
            )
        self._guard_capacity()
        table[key] = record
        self._count += 1
        return record

    def append_assumption(self, assumption: Assumption) -> Assumption:
        if not isinstance(assumption, Assumption):
            raise MalformedInputError(
                f"append_assumption expects an Assumption, got {assumption!r}"
            )
        return self._append(self._assumptions, assumption)

    def append_model(self, model: Model) -> Model:
        if not isinstance(model, Model):
            raise MalformedInputError(f"append_model expects a Model, got {model!r}")
        return self._append(self._models, model)

    def append_theory(self, theory: Theory) -> Theory:
        if not isinstance(theory, Theory):
            raise MalformedInputError(f"append_theory expects a Theory, got {theory!r}")
        return cast(Theory, self._append(self._models, theory))

    @staticmethod
    def _validate_id(id: Id, expected: IdKind) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError(f"model lookup id must be an Id, got {id!r}")
        if id.kind is not expected:
            raise MalformedInputError(
                f"model lookup id must be a {expected.name}-kind Id, got {id.kind}"
            )

    @staticmethod
    def _validate_version(version: Version | None) -> None:
        if version is not None and not isinstance(version, Version):
            raise MalformedInputError(
                f"model lookup version must be a Version or None, got {version!r}"
            )

    def _lookup(
        self,
        table: dict[tuple[Id, Version], R],
        id: Id,
        version: Version | None,
    ) -> R | None:
        self._validate_version(version)
        if version is not None:
            return table.get((id, version))
        return self._latest_for(table, id)

    def assumption(self, id: Id, version: Version | None = None) -> Assumption | None:
        self._validate_id(id, IdKind.ASSUMPTION)
        return self._lookup(self._assumptions, id, version)

    def model(self, id: Id, version: Version | None = None) -> Model | None:
        self._validate_id(id, IdKind.MODEL)
        return self._lookup(self._models, id, version)

    def theory(self, id: Id, version: Version | None = None) -> Theory | None:
        record = self.model(id, version)
        return record if isinstance(record, Theory) else None

    def assumptions(self) -> tuple[Assumption, ...]:
        return tuple(self._assumptions.values())

    def models(self) -> tuple[Model, ...]:
        return tuple(self._models.values())

    def theories(self) -> tuple[Theory, ...]:
        return tuple(
            record for record in self._models.values() if isinstance(record, Theory)
        )
