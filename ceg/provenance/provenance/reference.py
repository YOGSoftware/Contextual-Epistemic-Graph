"""Reference in-memory lineage store with immutable revision histories.

The store distinguishes a stable :class:`core.Id` from an immutable
``(Id, Version)`` revision. Replaying equal content at the same revision is
idempotent, conflicting content at that revision is tampering, and appending a
version older than the current latest revision is a typed stale-version error.
Only a strictly newer version extends a history; no revision is overwritten.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Any, Protocol, TypeVar

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    StaleVersionError,
    Version,
)

from .activity import Activity
from .agent import AgentRef
from .anchor import ProvenanceAnchor
from .derivation import Derivation
from .entity import ProvenanceEntity
from .record import ProvenanceRecord
from .revision import EntityRevisionRef

__all__ = ["InMemoryLineageStore"]

MAX_RECORDS = 100_000


class _Revisioned(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def version(self) -> Version: ...


R = TypeVar("R", bound=_Revisioned)
RevisionTable = dict[Id, dict[Version, R]]


def _content_key(record: Any) -> tuple[object, ...]:
    """Return semantic content identity, excluding the recording timestamp."""
    names = tuple(f.name for f in fields(record) if f.name != "timestamp")
    return tuple(getattr(record, name) for name in names)


@dataclass
class InMemoryLineageStore:
    """Append-only, revision-aware in-memory reference implementation."""

    _anchors: RevisionTable[ProvenanceAnchor] = field(default_factory=dict)
    _entities: RevisionTable[ProvenanceEntity] = field(default_factory=dict)
    _activities: RevisionTable[Activity] = field(default_factory=dict)
    _agents: RevisionTable[AgentRef] = field(default_factory=dict)
    _derivations: RevisionTable[Derivation] = field(default_factory=dict)
    _count: int = 0

    def _guard_capacity(self) -> None:
        if self._count >= MAX_RECORDS:
            raise ResourceLimitError(f"lineage store exceeds {MAX_RECORDS} records")

    def _append(self, table: RevisionTable[R], record: R) -> R:
        id = record.id
        version = record.version
        history = table.get(id)
        if history is not None and version in history:
            prior = history[version]
            if _content_key(record) == _content_key(prior):
                return prior
            raise AdversarialInputError(
                "immutable lineage revision reused with different content: "
                f"{id}@{version}"
            )
        if history is not None:
            latest_version = next(reversed(history))
            if version < latest_version:
                raise StaleVersionError(
                    f"cannot append stale lineage revision {id}@{version}; "
                    f"latest is {latest_version}"
                )
        for other in self._tables():
            if other is not table and id in other:
                raise AdversarialInputError(
                    f"lineage id reused across record categories: {id}"
                )
        self._guard_capacity()
        table.setdefault(id, {})[version] = record
        self._count += 1
        return record

    def _tables(self) -> tuple[RevisionTable[Any], ...]:
        return (
            self._anchors,
            self._entities,
            self._activities,
            self._agents,
            self._derivations,
        )

    def _require_provenance(self, record: ProvenanceRecord) -> None:
        if self.latest_anchor(record.provenance.record) is None:
            raise MalformedInputError(
                "record references an unrecorded provenance anchor: "
                f"{record.provenance.record}"
            )

    def append_anchor(self, anchor: ProvenanceAnchor) -> ProvenanceAnchor:
        if not isinstance(anchor, ProvenanceAnchor):
            raise MalformedInputError(
                f"append_anchor expects a ProvenanceAnchor, got {anchor!r}"
            )
        if (
            anchor.parent is not None
            and self.latest_anchor(anchor.parent.record) is None
        ):
            raise MalformedInputError(
                f"anchor references an unrecorded parent: {anchor.parent.record}"
            )
        self._require_acyclic_anchor(anchor)
        return self._append(self._anchors, anchor)

    def _require_acyclic_anchor(self, anchor: ProvenanceAnchor) -> None:
        """Reject a revision whose latest-parent chain reaches its own ID."""
        parent = anchor.parent
        visited = {anchor.id}
        while parent is not None:
            if parent.record in visited:
                raise MalformedInputError(
                    f"anchor revision creates a parent cycle: {anchor.id}"
                )
            visited.add(parent.record)
            prior = self.latest_anchor(parent.record)
            if prior is None:
                return  # The immediate dangling-parent guard reports this case.
            parent = prior.parent

    def append_entity(self, entity: ProvenanceEntity) -> ProvenanceEntity:
        if not isinstance(entity, ProvenanceEntity):
            raise MalformedInputError(
                f"append_entity expects a ProvenanceEntity, got {entity!r}"
            )
        self._require_provenance(entity)
        return self._append(self._entities, entity)

    def append_activity(self, activity: Activity) -> Activity:
        if not isinstance(activity, Activity):
            raise MalformedInputError(
                f"append_activity expects an Activity, got {activity!r}"
            )
        self._require_provenance(activity)
        return self._append(self._activities, activity)

    def append_agent(self, agent: AgentRef) -> AgentRef:
        if not isinstance(agent, AgentRef):
            raise MalformedInputError(
                f"append_agent expects an AgentRef, got {agent!r}"
            )
        self._require_provenance(agent)
        return self._append(self._agents, agent)

    def append_derivation(self, derivation: Derivation) -> Derivation:
        if not isinstance(derivation, Derivation):
            raise MalformedInputError(
                f"append_derivation expects a Derivation, got {derivation!r}"
            )
        self._require_provenance(derivation)
        if self.entity(derivation.derived.id, derivation.derived.version) is None:
            raise MalformedInputError(
                "derivation references an unrecorded derived entity revision: "
                f"{derivation.derived.id}@{derivation.derived.version}"
            )
        if self.entity(derivation.used.id, derivation.used.version) is None:
            raise MalformedInputError(
                "derivation references an unrecorded used entity revision: "
                f"{derivation.used.id}@{derivation.used.version}"
            )
        if (
            derivation.activity is not None
            and self.activity(derivation.activity.id, derivation.activity.version)
            is None
        ):
            raise MalformedInputError(
                "derivation references an unrecorded activity revision: "
                f"{derivation.activity.id}@{derivation.activity.version}"
            )
        return self._append(self._derivations, derivation)

    def anchor(self, id: Id, version: Version) -> ProvenanceAnchor | None:
        return self._exact(self._anchors, id, version, IdKind.PROVENANCE)

    def entity(self, id: Id, version: Version) -> ProvenanceEntity | None:
        return self._exact(self._entities, id, version, IdKind.ENTITY)

    def activity(self, id: Id, version: Version) -> Activity | None:
        return self._exact(self._activities, id, version, IdKind.ACTIVITY)

    def agent(self, id: Id, version: Version) -> AgentRef | None:
        return self._exact(self._agents, id, version, IdKind.AGENT)

    def derivation(self, id: Id, version: Version) -> Derivation | None:
        return self._exact(self._derivations, id, version, IdKind.DERIVATION)

    def latest_anchor(self, id: Id) -> ProvenanceAnchor | None:
        return self._latest(self._anchors, id, IdKind.PROVENANCE)

    def latest_entity(self, id: Id) -> ProvenanceEntity | None:
        return self._latest(self._entities, id, IdKind.ENTITY)

    def latest_activity(self, id: Id) -> Activity | None:
        return self._latest(self._activities, id, IdKind.ACTIVITY)

    def latest_agent(self, id: Id) -> AgentRef | None:
        return self._latest(self._agents, id, IdKind.AGENT)

    def latest_derivation(self, id: Id) -> Derivation | None:
        return self._latest(self._derivations, id, IdKind.DERIVATION)

    def anchor_history(self, id: Id) -> tuple[ProvenanceAnchor, ...]:
        return self._history(self._anchors, id, IdKind.PROVENANCE)

    def entity_history(self, id: Id) -> tuple[ProvenanceEntity, ...]:
        return self._history(self._entities, id, IdKind.ENTITY)

    def activity_history(self, id: Id) -> tuple[Activity, ...]:
        return self._history(self._activities, id, IdKind.ACTIVITY)

    def agent_history(self, id: Id) -> tuple[AgentRef, ...]:
        return self._history(self._agents, id, IdKind.AGENT)

    def derivation_history(self, id: Id) -> tuple[Derivation, ...]:
        return self._history(self._derivations, id, IdKind.DERIVATION)

    def derivations(self, entity: EntityRevisionRef) -> tuple[Derivation, ...]:
        if not isinstance(entity, EntityRevisionRef):
            raise MalformedInputError(
                f"derivations expects an EntityRevisionRef, got {entity!r}"
            )
        return tuple(d for d in self.all_derivations() if d.derived == entity)

    @staticmethod
    def _validate_record_id(id: Id, expected: IdKind) -> None:
        if not isinstance(id, Id):
            raise MalformedInputError(f"lineage lookup id must be an Id, got {id!r}")
        if id.kind is not expected:
            raise MalformedInputError(
                f"lineage lookup id must be a {expected.name}-kind Id, got {id.kind}"
            )

    @staticmethod
    def _validate_version(version: Version) -> None:
        if not isinstance(version, Version):
            raise MalformedInputError(
                f"lineage lookup version must be a Version, got {version!r}"
            )

    def _exact(
        self,
        table: RevisionTable[R],
        id: Id,
        version: Version,
        expected: IdKind,
    ) -> R | None:
        self._validate_record_id(id, expected)
        self._validate_version(version)
        return table.get(id, {}).get(version)

    def _latest(self, table: RevisionTable[R], id: Id, expected: IdKind) -> R | None:
        self._validate_record_id(id, expected)
        history = table.get(id)
        return next(reversed(history.values())) if history else None

    def _history(
        self, table: RevisionTable[R], id: Id, expected: IdKind
    ) -> tuple[R, ...]:
        self._validate_record_id(id, expected)
        return tuple(table.get(id, {}).values())

    @staticmethod
    def _all(table: RevisionTable[R]) -> tuple[R, ...]:
        return tuple(
            record for history in table.values() for record in history.values()
        )

    def anchors(self) -> tuple[ProvenanceAnchor, ...]:
        return self._all(self._anchors)

    def entities(self) -> tuple[ProvenanceEntity, ...]:
        return self._all(self._entities)

    def activities(self) -> tuple[Activity, ...]:
        return self._all(self._activities)

    def agents(self) -> tuple[AgentRef, ...]:
        return self._all(self._agents)

    def all_derivations(self) -> tuple[Derivation, ...]:
        return self._all(self._derivations)
