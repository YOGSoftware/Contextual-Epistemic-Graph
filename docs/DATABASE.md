# Persistence Architecture

## Implemented baseline

The storage package implements in-memory and SQLite repository adapters,
immutable record histories, exact/latest queries, stale-version policy,
transactions and rollback, snapshots, authorization, provenance-bearing
migrations, and explicit versioned codecs. ADR 0012 defines revision histories;
ADR 0014 defines payload/snapshot semantics.

The researcher workbench uses SQLiteRepositoryAdapter when given a path and
registers every nested domain dataclass/enum with ExplicitDomainJsonCodec. The
codec does not load import paths from stored bytes. Claim updates append exact
versions, and reopening the database restores contexts, evidence, copied-source
links, dependencies, and provenance.

This baseline is for local research. It does not select or implement a
production multi-user database service.

Persistence follows domain requirements: stable IDs, typed relations, transactions, immutable evidence blobs, temporal versions, provenance events, graph traversal, lexical/vector candidate search, retention, access control, and reproducible snapshots.

**CEG decision:** domain modules define repository ports; storage adapters map them to technology. API DTOs, domain objects, and persistence records remain distinct.

A PostgreSQL + object storage + optional vector extension baseline offers transactions and operational simplicity; a specialized RDF or property-graph store may improve standards interoperability or traversals. Event stores can preserve histories but complicate projections. No backend is selected until workloads test traversal latency, temporal queries, integrity, portability, backup, and cost.

Large source artifacts use content hashes, immutable object storage, rights metadata, and separate extracted representations. Embeddings are derived/versioned indexes, not evidence. Every migration includes compatibility, rollback, and provenance effects.

See [Knowledge Graph](KNOWLEDGE_GRAPH.md), [API](API.md), and [ADR 0004](adr/0004-storage-abstraction.md).
