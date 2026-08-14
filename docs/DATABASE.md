# Persistence Architecture

Persistence follows domain requirements: stable IDs, typed relations, transactions, immutable evidence blobs, temporal versions, provenance events, graph traversal, lexical/vector candidate search, retention, access control, and reproducible snapshots.

**CEG decision:** domain modules define repository ports; storage adapters map them to technology. API DTOs, domain objects, and persistence records remain distinct.

A PostgreSQL + object storage + optional vector extension baseline offers transactions and operational simplicity; a specialized RDF or property-graph store may improve standards interoperability or traversals. Event stores can preserve histories but complicate projections. No backend is selected until workloads test traversal latency, temporal queries, integrity, portability, backup, and cost.

Large source artifacts use content hashes, immutable object storage, rights metadata, and separate extracted representations. Embeddings are derived/versioned indexes, not evidence. Every migration includes compatibility, rollback, and provenance effects.

See [Knowledge Graph](KNOWLEDGE_GRAPH.md), [API](API.md), and [ADR 0004](adr/0004-storage-abstraction.md).
