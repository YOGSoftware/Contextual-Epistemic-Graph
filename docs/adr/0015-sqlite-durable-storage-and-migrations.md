# ADR 0015: SQLite Durable Storage and Versioned Codec Migrations

## Status

Accepted for the local durable baseline on 2026-08-15. ADRs 0004, 0012, and
0014 remain in force. SQLite is an adapter choice, not a domain dependency or a
claim that it is the final distributed backend.

## Context

ADR 0012 requires immutable `(Id, Version)` histories, exact/latest queries,
typed stale rejection, and version-pinned derivations. ADR 0014 requires
immutable persistence envelopes and reproducible snapshots. The in-memory
adapter established those semantics but could not survive restart, group writes
atomically, migrate schemas, enforce access policy, or safely decode durable
payloads.

## Decision

Storage adds a stdlib-only `SQLiteRepositoryAdapter` behind the unchanged
`RepositoryAdapter`, plus `TransactionalRepositoryAdapter` and
`MigrationAdapter` capability protocols.

- Records, events, and snapshots use `(id_kind, id_value, major, minor, patch)`
  primary keys. Exact, latest, and ordered-history queries preserve ADR 0012.
- Same-revision equal content is idempotent; different content is adversarial;
  an absent older version is stale. No accepted revision is overwritten.
- A public transaction context uses `BEGIN IMMEDIATE`; failures roll back the
  unit. Nested units use savepoints. Single commands are atomic.
- Snapshot membership tables reference exact record/event revisions and blob
  identities. Later revisions cannot change an earlier snapshot. The ADR 0014
  digest is recomputed when snapshots are reconstructed.
- Every semantic row retains provenance, UTC timestamp, uncertainty, and a
  verification hash. Integrity mismatch raises `AdversarialInputError`.
- `PayloadCodec` is identified by exact `(name, version)`. `CodecRegistry`
  never guesses compatibility. The default canonical structural JSON codec
  reconstructs only safe immutable primitives and core values; arbitrary
  domain objects need an explicitly registered codec. Pickle and data-directed
  imports are forbidden.
- `SchemaMigration` includes version, name, provenance, reversible statements,
  and a checksum. Applied history is verified before change. Apply and rollback
  are transactional, and an append-only migration event log retains action,
  schema provenance, authenticated actor, and time even after rollback.
- `Principal` and `AuthorizationPolicy` are injected. The role policy denies by
  default and checks `READ`, `APPEND`, `SNAPSHOT`, `MIGRATE`, and `ROLLBACK`
  separately. Authentication remains an application concern.
- SQLite foreign keys, WAL, `synchronous=FULL`, parameterized values, and a
  bounded busy timeout are enabled. Backup, encryption-at-rest, replication,
  retention, and multi-process policy distribution remain deployment concerns.

## Benchmark decision

The reproducible synthetic v1 microbenchmark uses 500 immutable records, nine
repetitions, a fixed seed, and 2,000 bootstrap samples. On the recorded Apple
arm64/Python 3.14.6/SQLite 3.53.4 environment, a transactionally batched SQLite
append had median 8.318 ms (95% bootstrap interval 8.105–8.522 ms), versus
0.234 ms in memory. Five hundred exact SQLite reads had median 10.161 ms
(10.086–10.717 ms), versus 0.160 ms in memory. The median database occupied
274,432 bytes (548.86 bytes/record). These are local microbenchmark results,
not service SLOs; see `ceg/storage/BENCHMARK_REPORT.md`.

SQLite is accepted as the bounded local durable baseline because it preserves
the semantic contract with no new runtime dependency and has measured costs
suitable for tests, research workspaces, and single-node applications.

## Migration and impact

This is additive. Existing `RepositoryAdapter` clients and the in-memory
adapter remain valid. Durable clients must supply a principal/policy and retain
every codec version needed to read their history. Removing a codec while rows
reference it produces `UnsupportedSemanticsError`, not lossy fallback.

## Alternatives

- Pickle or reflective dataclass reconstruction: rejected as unsafe and
  compatibility-opaque.
- Store only latest values: rejected because it violates ADR 0012.
- Snapshot latest-ID pointers: rejected because replay would change as history
  grows.
- PostgreSQL as the first durable adapter: deferred until concurrent/networked
  workloads justify its deployment cost.

## Revisit conditions

Revisit for sustained multi-writer/network workloads, encrypted storage,
replication, online migration, or performance outside the benchmark envelope.
Never weaken immutable history, exact codec selection, provenance, atomicity,
or version-pinned snapshot membership.
