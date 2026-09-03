# storage Implementation Report

## Status

**READY for the bounded local durable baseline.** The technology-neutral port,
in-memory reference, transactional SQLite adapter, reversible migration and
codec contracts, authorization boundary, benchmark, eight-module durable
manifest round-trip, and eleven-module repository integration are implemented.

## Implemented

- `Record[T]`: immutable persistence envelope carrying exact domain ID/version,
  provenance, timestamp, optional uncertainty, and a deeply immutable payload.
  Identified/versioned payloads must match the envelope.
- `Event`: canonical `EVENT`-kind, append-only audit record with immutable
  optional payload.
- `BlobRef`: canonical `SOURCE`-kind content-addressed artifact reference with
  digest, algorithm, size, rights/content metadata, provenance, and uncertainty.
- `Snapshot`: canonical `SNAPSHOT`-kind reproducible projection over records,
  events, and blobs. Its SHA-256 digest is structurally computed and verified.
- `RepositoryAdapter`: typed append/query/snapshot protocol with exact, latest,
  history, and plural queries.
- `InMemoryRepositoryAdapter`: non-canonical reference implementation with
  immutable revision histories, idempotent replay, tamper detection, typed stale
  rejection, absent-query abstention, deterministic ordering, and capacity
  bounds.
- `SQLiteRepositoryAdapter`: durable stdlib adapter with atomic/nested
  transactions, restart-safe exact/latest/history queries, exact-revision
  snapshot membership, row integrity verification, and WAL/FULL durability
  settings.
- `SchemaMigration` / `MigrationRunner`: ordered checksum verification,
  migration provenance, authenticated actor audit, atomic apply, and explicit
  rollback.
- `PayloadCodec` / `CodecRegistry`: exact name/version compatibility and a safe
  canonical structural JSON baseline without pickle or reflective imports.
- `ExplicitDomainJsonCodec`: application-configured immutable tag-to-type
  allowlist for frozen dataclasses/enums, canonical nested encoding, schema
  fingerprint compatibility, depth/size bounds, and no data-directed imports.
- `Principal` / `AuthorizationPolicy`: deny-by-default action checks for read,
  append, snapshot, migrate, and rollback.

## Files Changed

- `storage/__init__.py` — public exports.
- `storage/records.py` — Record, Event, BlobRef, Snapshot and validation/digest
  invariants.
- `storage/ports.py` — technology-neutral repository protocol.
- `storage/reference.py` — in-memory reference contract adapter.
- `storage/sqlite.py` — durable transactional adapter.
- `storage/migrations.py`, `storage/codecs.py`, `storage/auth.py` — schema,
  serialization, and access-control contracts.
- `storage/uncertainty.py` — storage-owned uncertainty note.
- `tests/` — record, adapter, dependency, failure, revision, snapshot, and
  security regressions.
- `pyproject.toml` — module test/package configuration.
- `docs/adr/0014-storage-persistence-baseline.md` — baseline and core identity
  impact decision.
- `docs/adr/0015-sqlite-durable-storage-and-migrations.md` and
  `BENCHMARK_REPORT.md` — durable decision and measured workload.
- `scripts/verify_core_ontology.sh` and the completed-module integration test —
  storage gate and eleven-module integration coverage.

## Public Interfaces

Exports additionally include `SQLiteRepositoryAdapter`, transactional and
migration capability protocols, versioned codec/registry types, migration
types, and authorization types/actions.

The repository port exposes:

- append commands for records and events;
- immutable blob put;
- reproducible snapshot creation;
- exact/latest/history queries for records, events, and snapshots;
- blob lookup and deterministic plural projections.

Absent exact/latest lookups return `None`; absent histories return empty tuples.

## Important Decisions

- Storage owns persistence records/adapters, not canonical domain objects or API
  DTOs (ADR 0004).
- SQLite is the measured bounded local backend under ADR 0015; it is not a
  canonical domain dependency or a distributed-backend decision.
- Record/event payloads are restricted to immutable primitives, tuples, enums,
  and recursively frozen dataclasses. This prevents post-append mutation from
  rewriting history.
- Same-revision equal replay is idempotent; conflicting content is adversarial;
  an absent older revision is stale; only a newer version extends history.
- Blob identity is immutable across content and metadata. Timestamp is excluded
  from replay content identity, consistent with sibling reference stores.
- Snapshots sort included revisions and verify a process-stable structural
  SHA-256 digest; they remain derived, non-canonical projections.
- `EVENT` and `SNAPSHOT` extend core identity taxonomy under ADR 0014.
- Durable snapshot membership pins exact revisions. Codec reads require the
  persisted exact name/version; no compatibility is guessed.
- Domain codecs instantiate only pre-registered types. A changed registry
  fingerprint is an unsupported compatibility contract, even when a caller
  reuses the same codec name/version.

## Dependency Assumptions

Production code imports only `core` and stdlib (including stdlib SQLite). Domain values are accepted
structurally as immutable payloads; storage does not import ontology,
provenance, context, evidence, models, graph, downstream API/application code,
or concrete backends. This matches `core -> storage` and preserves acyclic
dependency direction.

## Tests Added

The 61 storage tests cover the earlier semantic suite plus:

- record/event/blob/snapshot construction and provenance preservation;
- canonical ID kinds and malformed types;
- immutable payload and envelope matching;
- exact/latest/history round-trips and absent lookup abstention;
- idempotent replay, conflicting revision tampering, stale append rejection,
  allowed version gaps, and capacity limits;
- full blob metadata immutability;
- deterministic snapshots, digest verification, and snapshot histories;
- dependency-boundary scanning.
- restart durability, transactions/savepoints and rollback, ADR 0012 stale and
  replay behavior, exact snapshot pinning, per-action authorization, reversible
  migrations and migration audit provenance, checksum/row tampering, and exact
  codec compatibility failures.
- deterministic explicit-domain round trips, immutable registry copying,
  unregistered/forged type rejection, and same-key schema mismatch failure.

The completed-module integration scenario persists ontology, context, evidence,
models, graph traversal/projection, and provenance-bearing values, then verifies
exact retrieval, histories, event/blob preservation, and snapshot reproduction.
The ADR 0021 integration additionally persists a complete nested
retrieval/reasoning/novelty selection trace and reconstructs it after restart.

## Verification Commands

```text
cd ceg/storage
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core ../context/.venv/bin/python -m mypy storage tests
../context/.venv/bin/python -m ruff check --no-cache storage tests
../context/.venv/bin/python -m ruff format --check --no-cache storage tests

cd ../..
sh scripts/verify_core_ontology.sh
git diff --check
```

## Verification Results

- storage pytest: **61 passed**;
- storage mypy: **Success, no issues**;
- storage Ruff lint/format: **passed**;
- twelve-module integration: **12 passed**;
- full twelve-module repository runner: **837 passed**; all mypy and Ruff gates
  passed; `git diff --check` passed.

## Known Limitations

- SQLite is a bounded single-node adapter. Network concurrency, backup policy,
  retention, encryption-at-rest, replication, and online migrations remain
  deployment work.
- Payload support deliberately excludes mutable containers and arbitrary opaque
  objects; adapters need an explicit codec/migration contract before accepting
  broader representations.
- BlobRef verifies metadata shape but cannot verify content bytes because the
  port stores references, not artifact bodies.
- Storage timestamps require timezone-aware UTC. Upstream values using naive or
  non-UTC timestamps must be normalized by the application adapter first.
- Application codecs must remain registered while history references them;
  domain dataclasses are deliberately not reconstructed reflectively.

## Deferred Work

- PostgreSQL/distributed adapters after representative concurrent benchmarks.
- Encryption, retention, backup/restore drills, object-body, and derived-index
  adapters.
- API/application integration once those downstream modules are implemented.

## Contract Changes

ADR 0015 adds durable capabilities behind ADR 0014's port. ADR 0014 adds
`EVENT` and `SNAPSHOT` to `core.IdKind`. These are additive
pre-release identity extension. No domain module imports storage; the repository
integration path only adapts complete domain values into storage records.

## Security Notes

- Missing provenance, malformed identities, stale writes, conflicting replays,
  and capacity exhaustion use distinct typed core failures.
- Deeply immutable payload validation prevents mutation/replay attacks against
  accepted history.
- Blob replay compares digest, algorithm, size, provenance, rights, content
  type, and uncertainty rather than silently accepting metadata substitution.
- Snapshot construction recomputes its digest and rejects forged fingerprints.
- External text/digests are bounded and hex-validated where appropriate.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior through public contracts | PASS | Reference and durable adapters; 61 tests |
| Typed interfaces and failures | PASS | mypy clean; typed core failures and absent-query abstention |
| Provenance/identity/version preservation | PASS | record invariants, durable manifest round-trip, and eleven-module repository integration |
| Append/version and reproducible indexes | PASS | replay/tamper/stale/history and digest regression tests |
| Security/adversarial coverage | PASS | immutable payload, metadata tamper, digest forgery, capacity tests |
| Dependency and scope discipline | PASS | dependency scan; core + stdlib only; no concrete backend |
| Docs/ADR current | PASS | ADRs 0014/0015/0021, benchmark, and this report |
| Benchmark gate | PASS | Synthetic v1, fixed seed, latency CI and resource cost |
| Durable migrations | PASS | Atomic apply/rollback, checksum, provenance and actor audit |

Overall Definition of Done: **PASS** for the bounded local durable milestone.
The report does not claim distributed production readiness.
