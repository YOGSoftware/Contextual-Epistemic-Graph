# ADR 0014: Storage Defines a Repository Port and Persistence Records

## Status

Accepted for the implemented storage baseline on 2026-08-15. ADR 0004 (domain
storage-independence) remains in force; this ADR scopes the storage module's
first bounded implementation.

## Context

The `storage` module owns technology-neutral persistence adapters and
migrations. Per ADR 0004, domain modules define repository ports and storage
adapters map them to technology; per the module contract, storage defines ports
and semantic records only and must not commit implementation details before
experiments. Concrete storage technology (SQL, object storage, event stores,
vector extensions) is deliberately not selected until workloads are benchmarked.

The module was empty, so this ADR records the first bounded baseline: the
persistence value records and the abstract repository port that concrete
adapters will implement.

## Decision

Storage defines immutable, versioned semantic records and one abstract
technology-neutral port:

- `Record` — an immutable persistence envelope carrying `Id`, `Version`,
  `ProvenanceRef`, UTC timestamp, optional `Uncertainty`, and a supported deeply
  immutable domain `payload`. Identified/versioned payloads must match
  the record envelope. Persistence records are distinct from API DTOs and
  canonical domain objects.
- `Event` — an immutable, append-only audit event with an external `kind`
  label and optional payload. Events preserve histories and are never
  overwritten or deleted.
- `BlobRef` — a content-addressed reference to an immutable object-storage
  artifact: hex `digest` under an `algorithm`, byte `size`, optional
  `content_type` and `rights`, plus provenance. Large source artifacts are
  stored as immutable content (DATABASE.md).
- `Snapshot` — a reproducible, non-canonical projection of store state: the
  records/events/blobs present at a point plus a deterministic `digest`
  fingerprint so reproducibility is verifiable. Snapshot construction checks
  the canonical structural digest rather than trusting a caller-supplied hash.
  Derived indexes are reproducible and non-canonical.
- `RepositoryAdapter` — a `Protocol` port with append commands
  (`append_record`, `append_event`, `put_blob`, `create_snapshot`) and
  exact/latest/history/plural queries that return immutable results, including
  explicit latest snapshot lookup.
- `InMemoryRepositoryAdapter` — a non-canonical reference implementation
  with immutable `(Id, Version)` histories and the uniform append policy of
  ADR 0012: idempotent replay, tamper detection, typed stale-version failure,
  no overwrite/delete, capacity bound (`ResourceLimitError`), absent-lookup
  abstention (`None`), and reproducible snapshots.

To give storage-owned domain objects distinct stable identities, `EVENT` and
`SNAPSHOT` were added to `core.IdKind` following the precedent set by the graph
module's node/edge/path kinds. Blob references retain canonical `SOURCE` IDs;
generic records retain the ID of their domain payload. These are additive,
backward-compatible core changes; no existing consumer changes.

Public `Event`, `BlobRef`, and `Snapshot` constructors enforce their canonical
ID kinds so invalid values cannot exist merely because they have not yet
reached the reference adapter. Blob replay compares all semantic metadata
(excluding recording timestamp), preventing changed provenance, rights, size,
or content metadata from being silently discarded under an existing ID.

## Alternatives

- Pick a concrete backend (PostgreSQL/object storage/RDF) now: rejected because
  storage must not commit implementation details before experiments, and backend
  choice is an open decision pending workload benchmarks.
- Make records mutable or overwrite-by-id: rejected because storage is
  append/version oriented and derived indexes must stay reproducible.
- Reuse existing `IdKind` values (e.g. `PROVENANCE` for events or `RESULT` for
  snapshots): rejected because it would conflate distinct record categories,
  violating the "preserve identity" invariant.

## Consequences

Persistence is auditable and append-oriented through a small typed port;
provenance and uncertainty are carried on every record/result; absent lookups
abstain rather than error ("unknown is valid"). Durable SQLite persistence,
migrations, transactions, codec compatibility, and access authorization are
specified by ADR 0015. Retention, encryption, replication, and distributed
persistence remain open.

## Migration and impact

`EVENT` and `SNAPSHOT` are additive `core.IdKind` members; no existing enum
semantics change.
Storage imports only core plus stdlib, consistent with docs/MODULE_MAP.md
(`core -> storage`). The SQLite adapter remains behind this port. Cross-module
integration persists safe structural revision manifests; domain object
reconstruction requires an explicitly registered codec (ADR 0015).

## Research basis

This is a CEG architecture decision informed by the repository's append/version
audit policy and content-addressed immutable artifact storage (DATABASE.md);
it reuses core `Version`/`ProvenanceRef` and the ADR 0012 revision semantics.

## Revisit conditions

Revisit when a validated workload requires semantics impossible to preserve
through the `RepositoryAdapter` port (ADR 0004's revisit condition), or when
the ADR 0015 SQLite benchmark envelope is exceeded. Never reintroduce mutable
or overwrite-by-id persistence semantics.
