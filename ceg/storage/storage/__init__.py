"""CEG storage module.

Owns technology-neutral persistence ports and semantic records: immutable,
versioned persistence records, append-only audit events, content-addressed blob
references, and reproducible snapshots, plus the abstract
:class:`RepositoryAdapter` port and a non-canonical in-memory reference
implementation (:class:`InMemoryRepositoryAdapter`). Consumes only core plus
stdlib (per docs/MODULE_MAP.md and ceg/storage/AGENTS.md); concrete storage
technology and derived indexes live behind the port and are not committed
before experiments.

Domain objects: RepositoryAdapter; Record; Event; BlobRef; Snapshot.
"""

from .ports import RepositoryAdapter
from .records import BlobRef, Event, Record, Snapshot
from .reference import InMemoryRepositoryAdapter
from .uncertainty import Uncertainty

__all__ = [
    "BlobRef",
    "Event",
    "InMemoryRepositoryAdapter",
    "Record",
    "RepositoryAdapter",
    "Snapshot",
    "Uncertainty",
]
