"""Lineage store port.

The provenance module defines ports and semantic records only; concrete
persistence/storage adapters are owned by the `storage` module. A
:class:`LineageStore` is the abstract append-only lineage interface: commands
append immutable records, queries return immutable results. A point lookup of
an unrecorded id returns ``None`` (abstention: "unknown is valid"); derived
index queries return reproducible projections over the appended records.
"""

from typing import Protocol

from core import Id, Version

from .activity import Activity
from .agent import AgentRef
from .anchor import ProvenanceAnchor
from .derivation import Derivation
from .entity import ProvenanceEntity
from .revision import EntityRevisionRef

__all__ = ["LineageStore"]


class LineageStore(Protocol):
    """Append-only lineage port.

    Implementations must retain every accepted immutable ``(Id, Version)``
    revision, reject overwrite/deletion and stale appends, return ``None`` for
    absent exact/latest lookups, and keep histories/indexes reproducible from
    appended records.
    """

    def append_anchor(self, anchor: ProvenanceAnchor) -> ProvenanceAnchor: ...

    def append_entity(self, entity: ProvenanceEntity) -> ProvenanceEntity: ...

    def append_activity(self, activity: Activity) -> Activity: ...

    def append_agent(self, agent: AgentRef) -> AgentRef: ...

    def append_derivation(self, derivation: Derivation) -> Derivation: ...

    def anchor(self, id: Id, version: Version) -> ProvenanceAnchor | None: ...

    def entity(self, id: Id, version: Version) -> ProvenanceEntity | None: ...

    def activity(self, id: Id, version: Version) -> Activity | None: ...

    def agent(self, id: Id, version: Version) -> AgentRef | None: ...

    def derivation(self, id: Id, version: Version) -> Derivation | None: ...

    def latest_anchor(self, id: Id) -> ProvenanceAnchor | None: ...

    def latest_entity(self, id: Id) -> ProvenanceEntity | None: ...

    def latest_activity(self, id: Id) -> Activity | None: ...

    def latest_agent(self, id: Id) -> AgentRef | None: ...

    def latest_derivation(self, id: Id) -> Derivation | None: ...

    def anchor_history(self, id: Id) -> tuple[ProvenanceAnchor, ...]: ...

    def entity_history(self, id: Id) -> tuple[ProvenanceEntity, ...]: ...

    def activity_history(self, id: Id) -> tuple[Activity, ...]: ...

    def agent_history(self, id: Id) -> tuple[AgentRef, ...]: ...

    def derivation_history(self, id: Id) -> tuple[Derivation, ...]: ...

    def derivations(self, entity: EntityRevisionRef) -> tuple[Derivation, ...]:
        """All derivation revisions whose ``derived`` is exactly ``entity``."""

    def anchors(self) -> tuple[ProvenanceAnchor, ...]: ...

    def entities(self) -> tuple[ProvenanceEntity, ...]: ...

    def activities(self) -> tuple[Activity, ...]: ...

    def agents(self) -> tuple[AgentRef, ...]: ...

    def all_derivations(self) -> tuple[Derivation, ...]: ...
