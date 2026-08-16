# storage Implementation Report

## Status

**PARTIAL — READY for the bounded technology-neutral baseline.** Persistence
records, the repository port, the in-memory contract adapter, adversarial
tests, and eight-module integration are implemented and green. Durable backend
migrations and the workload benchmark remain staged milestones.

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

## Files Changed

- `storage/__init__.py` — public exports.
- `storage/records.py` — Record, Event, BlobRef, Snapshot and validation/digest
  invariants.
- `storage/ports.py` — technology-neutral repository protocol.
- `storage/reference.py` — in-memory reference contract adapter.
- `storage/uncertainty.py` — storage-owned uncertainty note.
- `tests/` — record, adapter, dependency, failure, revision, snapshot, and
  security regressions.
- `pyproject.toml` — module test/package configuration.
- `docs/adr/0014-storage-persistence-baseline.md` — baseline and core identity
  impact decision.
- `scripts/verify_core_ontology.sh` and the completed-module integration test —
  storage gate and eight-module round-trip.

## Public Interfaces

Exported from `storage`: `Record`, `Event`, `BlobRef`, `Snapshot`,
`Uncertainty`, `RepositoryAdapter`, and `InMemoryRepositoryAdapter`.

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
- No SQL, RDF, property-graph, event-store, or object-store backend is selected
  before workload benchmarks.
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

## Dependency Assumptions

Production code imports only `core` and stdlib. Domain values are accepted
structurally as immutable payloads; storage does not import ontology,
provenance, context, evidence, models, graph, downstream API/application code,
or concrete backends. This matches `core -> storage` and preserves acyclic
dependency direction.

## Tests Added

The 41 storage tests cover:

- record/event/blob/snapshot construction and provenance preservation;
- canonical ID kinds and malformed types;
- immutable payload and envelope matching;
- exact/latest/history round-trips and absent lookup abstention;
- idempotent replay, conflicting revision tampering, stale append rejection,
  allowed version gaps, and capacity limits;
- full blob metadata immutability;
- deterministic snapshots, digest verification, and snapshot histories;
- dependency-boundary scanning.

The completed-module integration scenario persists ontology, context, evidence,
models, graph traversal/projection, and provenance-bearing values, then verifies
exact retrieval, histories, event/blob preservation, and snapshot reproduction.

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

- storage pytest: **41 passed**;
- storage mypy: **Success, no issues in 9 source files**;
- storage Ruff lint/format: **passed**;
- eight-module integration: **5 passed**;
- full eight-module repository runner: **544 passed**; all mypy and Ruff gates
  passed; `git diff --check` passed.

## Known Limitations

- The adapter is in-memory and non-durable; concurrency, transactions, backup,
  retention, encryption, authorization, and rollback are not implemented.
- Payload support deliberately excludes mutable containers and arbitrary opaque
  objects; adapters need an explicit codec/migration contract before accepting
  broader representations.
- BlobRef verifies metadata shape but cannot verify content bytes because the
  port stores references, not artifact bodies.
- Storage timestamps require timezone-aware UTC. Upstream values using naive or
  non-UTC timestamps must be normalized by the application adapter first.
- Snapshot digest compatibility across future schema/code migrations requires a
  versioned codec, which is deferred with migrations.

## Deferred Work

- Durable backend adapters and migrations, including compatibility, rollback,
  provenance effects, and transaction semantics.
- Backend/workload benchmark: dataset/version/license, latency/throughput,
  resource cost, portability, backup, and failure analysis.
- Access-control, encryption, retention, object-body, and derived-index adapters.
- API/application integration once those downstream modules are implemented.

## Contract Changes

ADR 0014 adds `EVENT` and `SNAPSHOT` to `core.IdKind`. This is an additive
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
| Owned behavior through public contracts | PASS | Public records/port/reference adapter; 41 tests |
| Typed interfaces and failures | PASS | mypy clean; typed core failures and absent-query abstention |
| Provenance/identity/version preservation | PASS | record invariants and eight-module integration round-trip |
| Append/version and reproducible indexes | PASS | replay/tamper/stale/history and digest regression tests |
| Security/adversarial coverage | PASS | immutable payload, metadata tamper, digest forgery, capacity tests |
| Dependency and scope discipline | PASS | dependency scan; core + stdlib only; no concrete backend |
| Docs/ADR current | PASS | ADR 0014 and this report |
| Benchmark gate | NOT IMPLEMENTED | Backend/workload selection remains staged pending experiments |
| Durable migrations | NOT IMPLEMENTED | Deferred until a backend and compatibility workload are selected |

Overall Definition of Done: **PARTIAL** because benchmark and durable migration
milestones remain unimplemented. The bounded semantic port/reference baseline
is READY and does not claim production durability.
