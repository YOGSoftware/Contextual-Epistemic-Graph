"""Reference in-memory lineage store.

A non-canonical, append-only reference implementation of :class:`LineageStore`
for tests and demonstration. The appended records are canonical; every query
result is a reproducible derived projection over them. This is not persistence
technology and is not the canonical storage adapter (owned by `storage`).

Append semantics (append/version oriented):
- an immutable record is never overwritten or deleted by id;
- re-appending an id with equal content is an idempotent replay (returns the
  stored record; timestamps are not part of content identity);
- re-appending an id with different content is tampering and raises
  :class:`AdversarialInputError`;
- a derivation must reference entities/activity already recorded in the store
  (lineage-integrity check; no forward references in this baseline).
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, TypeVar

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
)

from .activity import Activity
from .agent import AgentRef
from .anchor import ProvenanceAnchor
from .derivation import Derivation
from .entity import ProvenanceEntity
from .record import ProvenanceRecord

__all__ = ["InMemoryLineageStore"]

MAX_RECORDS = 100_000

R = TypeVar("R")


def _content_key(record: Any) -> tuple[object, ...]:
    """Content identity of a record, ignoring the auto timestamp."""
    names = tuple(f.name for f in fields(record) if f.name != "timestamp")
    return tuple(getattr(record, name) for name in names)


@dataclass
class InMemoryLineageStore:
    """Append-only in-memory lineage store (reference, non-canonical)."""

    _anchors: dict[Id, ProvenanceAnchor] = field(default_factory=dict)
    _entities: dict[Id, ProvenanceEntity] = field(default_factory=dict)
    _activities: dict[Id, Activity] = field(default_factory=dict)
    _agents: dict[Id, AgentRef] = field(default_factory=dict)
    _derivations: dict[Id, Derivation] = field(default_factory=dict)
    _count: int = 0

    def _guard_capacity(self) -> None:
        if self._count >= MAX_RECORDS:
            raise ResourceLimitError(f"lineage store exceeds {MAX_RECORDS} records")

    def _append(self, table: dict[Id, R], id: Id, record: R) -> R:
        if id in table:
            prior = table[id]
            if _content_key(record) == _content_key(prior):
                return prior  # idempotent replay (never adds; not subject to capacity)
            raise AdversarialInputError(
                f"immutable lineage id reused with different content: {id}"
            )
        for other in (
            self._anchors,
            self._entities,
            self._activities,
            self._agents,
            self._derivations,
        ):
            if other is not table and id in other:
                raise AdversarialInputError(
                    f"lineage id reused across record categories: {id}"
                )
        self._guard_capacity()
        table[id] = record
        self._count += 1
        return record

    def _require_provenance(self, record: ProvenanceRecord) -> None:
        provenance = record.provenance
        if provenance.record not in self._anchors:
            raise MalformedInputError(
                f"record references an unrecorded provenance anchor: "
                f"{provenance.record}"
            )

    def append_anchor(self, anchor: ProvenanceAnchor) -> ProvenanceAnchor:
        if not isinstance(anchor, ProvenanceAnchor):
            raise MalformedInputError(
                f"append_anchor expects a ProvenanceAnchor, got {anchor!r}"
            )
        if anchor.parent is not None and anchor.parent.record not in self._anchors:
            raise MalformedInputError(
                f"anchor references an unrecorded parent: {anchor.parent.record}"
            )
        return self._append(self._anchors, anchor.id, anchor)

    def append_entity(self, entity: ProvenanceEntity) -> ProvenanceEntity:
        if not isinstance(entity, ProvenanceEntity):
            raise MalformedInputError(
                f"append_entity expects a ProvenanceEntity, got {entity!r}"
            )
        self._require_provenance(entity)
        return self._append(self._entities, entity.id, entity)

    def append_activity(self, activity: Activity) -> Activity:
        if not isinstance(activity, Activity):
            raise MalformedInputError(
                f"append_activity expects an Activity, got {activity!r}"
            )
        self._require_provenance(activity)
        return self._append(self._activities, activity.id, activity)

    def append_agent(self, agent: AgentRef) -> AgentRef:
        if not isinstance(agent, AgentRef):
            raise MalformedInputError(
                f"append_agent expects an AgentRef, got {agent!r}"
            )
        self._require_provenance(agent)
        return self._append(self._agents, agent.id, agent)

    def append_derivation(self, derivation: Derivation) -> Derivation:
        if not isinstance(derivation, Derivation):
            raise MalformedInputError(
                f"append_derivation expects a Derivation, got {derivation!r}"
            )
        self._require_provenance(derivation)
        if derivation.derived not in self._entities:
            raise MalformedInputError(
                "derivation references an unrecorded derived entity: "
                f"{derivation.derived}"
            )
        if derivation.used not in self._entities:
            raise MalformedInputError(
                f"derivation references an unrecorded used entity: {derivation.used}"
            )
        if (
            derivation.activity is not None
            and derivation.activity not in self._activities
        ):
            raise MalformedInputError(
                f"derivation references an unrecorded activity: {derivation.activity}"
            )
        return self._append(self._derivations, derivation.id, derivation)

    def anchor(self, id: Id) -> ProvenanceAnchor | None:
        self._validate_record_id(id, IdKind.PROVENANCE)
        return self._anchors.get(id)

    def entity(self, id: Id) -> ProvenanceEntity | None:
        self._validate_record_id(id, IdKind.ENTITY)
        return self._entities.get(id)

    def activity(self, id: Id) -> Activity | None:
        self._validate_record_id(id, IdKind.ACTIVITY)
        return self._activities.get(id)

    def agent(self, id: Id) -> AgentRef | None:
        self._validate_record_id(id, IdKind.AGENT)
        return self._agents.get(id)

    def derivation(self, id: Id) -> Derivation | None:
        self._validate_record_id(id, IdKind.DERIVATION)
        return self._derivations.get(id)

    def derivations(self, entity: Id) -> tuple[Derivation, ...]:
        self._validate_record_id(entity, IdKind.ENTITY)
        return tuple(d for d in self._derivations.values() if d.derived == entity)

    @staticmethod
    def _validate_record_id(id: Id, expected: IdKind) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError(f"lineage lookup id must be an Id, got {id!r}")
        if id.kind is not expected:
            raise MalformedInputError(
                f"lineage lookup id must be a {expected.name}-kind Id, got {id.kind}"
            )

    def anchors(self) -> tuple[ProvenanceAnchor, ...]:
        return tuple(self._anchors.values())

    def entities(self) -> tuple[ProvenanceEntity, ...]:
        return tuple(self._entities.values())

    def activities(self) -> tuple[Activity, ...]:
        return tuple(self._activities.values())

    def agents(self) -> tuple[AgentRef, ...]:
        return tuple(self._agents.values())

    def all_derivations(self) -> tuple[Derivation, ...]:
        return tuple(self._derivations.values())
