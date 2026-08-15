"""CEG provenance module.

Owns append-only lineage of entities, activities, agents, and derivations,
PROV-O-aligned [W3C-PROV-O-2013]. Consumes only core (stable identifiers,
versions, provenance refs, typed failures); its auditable, versioned records
are consumed by evidence, validation, and storage. See ceg/provenance/AGENTS.md
and docs/MODULE_MAP.md.

Domain objects: ProvenanceEntity, Activity, AgentRef, Derivation.
Behavior: immutable semantic records plus an append-only lineage port
(:class:`LineageStore`) with a non-canonical in-memory reference implementation
(:class:`InMemoryLineageStore`). Concrete persistence adapters are owned by the
`storage` module.
"""

from .activity import Activity
from .agent import AgentRef
from .anchor import ProvenanceAnchor
from .derivation import Derivation
from .entity import ProvenanceEntity
from .ports import LineageStore
from .record import ProvenanceRecord
from .reference import InMemoryLineageStore
from .revision import ActivityRevisionRef, EntityRevisionRef
from .uncertainty import Uncertainty

__all__ = [
    "Activity",
    "ActivityRevisionRef",
    "AgentRef",
    "Derivation",
    "EntityRevisionRef",
    "InMemoryLineageStore",
    "LineageStore",
    "ProvenanceAnchor",
    "ProvenanceEntity",
    "ProvenanceRecord",
    "Uncertainty",
]
