"""CEG storage module.

Owns technology-neutral persistence ports and semantic records: immutable,
versioned persistence records, append-only audit events, content-addressed blob
references, and reproducible snapshots, plus the abstract
:class:`RepositoryAdapter` port, a non-canonical in-memory reference, and the
benchmarked local durable :class:`SQLiteRepositoryAdapter`. Versioned codecs,
transactional migrations, and authorization remain explicit capabilities
behind the port. The package consumes only core plus stdlib (per
docs/MODULE_MAP.md, ADR 0015, and ceg/storage/AGENTS.md).

Domain objects: RepositoryAdapter; Record; Event; BlobRef; Snapshot.
"""

from .auth import (
    AuthorizationError,
    AuthorizationPolicy,
    Principal,
    RoleAuthorizationPolicy,
    StorageAction,
)
from .codecs import (
    CodecRegistry,
    ExplicitDomainJsonCodec,
    PayloadCodec,
    StructuralJsonCodec,
)
from .migrations import INITIAL_SCHEMA, MigrationRunner, SchemaMigration
from .ports import MigrationAdapter, RepositoryAdapter, TransactionalRepositoryAdapter
from .records import BlobRef, Event, Record, Snapshot
from .reference import InMemoryRepositoryAdapter
from .sqlite import SQLiteRepositoryAdapter
from .uncertainty import Uncertainty

__all__ = [
    "INITIAL_SCHEMA",
    "AuthorizationError",
    "AuthorizationPolicy",
    "BlobRef",
    "CodecRegistry",
    "Event",
    "ExplicitDomainJsonCodec",
    "InMemoryRepositoryAdapter",
    "MigrationAdapter",
    "MigrationRunner",
    "PayloadCodec",
    "Principal",
    "Record",
    "RepositoryAdapter",
    "RoleAuthorizationPolicy",
    "SQLiteRepositoryAdapter",
    "SchemaMigration",
    "Snapshot",
    "StorageAction",
    "StructuralJsonCodec",
    "TransactionalRepositoryAdapter",
    "Uncertainty",
]
