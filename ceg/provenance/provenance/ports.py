"""Lineage store port.

The provenance module defines ports and semantic records only; concrete
persistence/storage adapters are owned by the `storage` module. A
:class:`LineageStore` is the abstract append-only lineage interface: commands
append immutable records, queries return immutable results. A point lookup of
an unrecorded id returns ``None`` (abstention: "unknown is valid"); derived
index queries return reproducible projections over the appended records.
"""

from typing import Protocol

from core import Id

from .activity import Activity
from .agent import AgentRef
from .anchor import ProvenanceAnchor
from .derivation import Derivation
from .entity import ProvenanceEntity

__all__ = ["LineageStore"]


class LineageStore(Protocol):
    """Append-only lineage port.

    Implementations must reject overwriting or deleting an immutable record by
    id (append/version oriented), return ``None`` for absent point lookups, and
    keep derived index results reproducible from the appended records.
    """

    def append_anchor(self, anchor: ProvenanceAnchor) -> ProvenanceAnchor: ...

    def append_entity(self, entity: ProvenanceEntity) -> ProvenanceEntity: ...

    def append_activity(self, activity: Activity) -> Activity: ...

    def append_agent(self, agent: AgentRef) -> AgentRef: ...

    def append_derivation(self, derivation: Derivation) -> Derivation: ...

    def anchor(self, id: Id) -> ProvenanceAnchor | None: ...

    def entity(self, id: Id) -> ProvenanceEntity | None: ...

    def activity(self, id: Id) -> Activity | None: ...

    def agent(self, id: Id) -> AgentRef | None: ...

    def derivation(self, id: Id) -> Derivation | None: ...

    def derivations(self, entity: Id) -> tuple[Derivation, ...]:
        """Derivations whose ``derived`` is ``entity`` (forward lineage)."""

    def anchors(self) -> tuple[ProvenanceAnchor, ...]: ...

    def entities(self) -> tuple[ProvenanceEntity, ...]: ...

    def activities(self) -> tuple[Activity, ...]: ...

    def agents(self) -> tuple[AgentRef, ...]: ...

    def all_derivations(self) -> tuple[Derivation, ...]: ...
