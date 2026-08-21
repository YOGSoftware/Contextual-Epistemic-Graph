# Provenance Module — Implementation Report

## Status

**PASS for the implemented bounded baseline.** ADR 0012 resolves the audited
revision-semantics gap: every lineage category retains immutable revision
history, the port separates exact/latest/history queries, stale appends are
typed, and derivations pin exact entity/activity revisions.

## Implemented

The `ceg/provenance` module owns append-only lineage of entities, activities,
agents, anchors, and derivations (PROV-O-aligned [W3C-PROV-O-2013]). It defines:

- immutable, versioned `ProvenanceEntity`, `Activity`, `AgentRef`, `Derivation`,
  and `ProvenanceAnchor` records;
- a shared `ProvenanceRecord` envelope carrying canonical `Id`, `Version`,
  `ProvenanceRef`, UTC timestamp, and optional `Uncertainty`;
- `EntityRevisionRef` and `ActivityRevisionRef` values for exact derivation
  inputs;
- the typed `LineageStore` port;
- a non-canonical `InMemoryLineageStore` reference implementation with
  immutable `(Id, Version)` histories, exact/latest/history queries,
  idempotent replay, tamper detection, typed stale-write rejection,
  exact-reference integrity, absent-lookup abstention, and a bounded revision
  count.

Concrete persistence adapters remain owned by `storage` and are out of scope.

## Public Interface

Exported from `provenance`:

- records: `ProvenanceAnchor`, `ProvenanceEntity`, `Activity`, `AgentRef`,
  `Derivation`, `ProvenanceRecord`, `Uncertainty`;
- references: `EntityRevisionRef`, `ActivityRevisionRef`;
- port/reference implementation: `LineageStore`, `InMemoryLineageStore`.

`LineageStore` commands and queries:

- `append_anchor/entity/activity/agent/derivation(record)` appends or
  idempotently replays one immutable revision;
- `anchor/entity/activity/agent/derivation(id, version)` returns one exact
  revision or `None`;
- `latest_anchor/entity/activity/agent/derivation(id)` returns the latest
  revision or `None`;
- `anchor/entity/activity/agent/derivation_history(id)` returns every revision
  for a stable ID in append order;
- `derivations(EntityRevisionRef)` returns every derivation revision whose
  derived target is that exact entity revision;
- plural projections return every stored revision deterministically.

All construction and lookup boundaries validate canonical kinds and types.
External labels/uncertainty reasons are length-bounded.

## Revision and Failure Semantics

For one stable record ID:

1. equal content at the same version is an idempotent replay (the stored object
   is returned; an auto-generated timestamp is not semantic content);
2. different content at the same version raises `AdversarialInputError`;
3. an absent version below the current latest raises `StaleVersionError`;
4. only a strictly newer version extends history; gaps are allowed;
5. no accepted revision is overwritten or deleted.

Derivations require their exact derived/used entity revisions and optional
activity revision to exist before append. Missing exact targets and dangling
provenance/anchor parents raise `MalformedInputError`. Missing point lookups
return `None`, and empty histories/indexes return empty tuples. Capacity raises
`ResourceLimitError`; missing record provenance raises
`MissingProvenanceError` during construction.

`ProvenanceRef` intentionally remains a stable anchor-ID reference. The store
uses explicit `latest_anchor` only to establish that the stable anchor exists;
exact anchor inspection is available through the revision query API.

## Architecture Decisions

- ADR 0007: provenance owns the semantic port; storage owns durable adapters.
- ADR 0009: canonical activity/derivation IDs and resolvable anchor roots.
- ADR 0012: immutable monotonic histories, exact/latest/history queries, stale
  policy, version-pinned derivations, and migration from ID-only calls.

Production imports remain `core` plus stdlib only. No downstream module,
persistence adapter, economics, governance, research, or benchmark code is
imported, so dependency direction remains `core -> provenance`.

## Tests

The module suite covers:

- record and revision-reference kind/type invariants;
- root/child anchor resolution and dangling references;
- immutable versions 1 and 2 under one stable ID;
- exact, latest, and complete history queries across record categories;
- idempotent replay, conflicting same-revision tampering, and stale append
  rejection without history mutation;
- derivations pinned to non-latest entity/activity revisions;
- rejection of missing exact targets and forward references;
- capacity, external text limits, absent lookup abstention, core type/error
  preservation, and forbidden dependency scans.

The repository integration suite also pins ontology validation activity and
entity revisions through the provenance port while later revisions coexist.

## Verification

Commands:

```text
ceg/provenance/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=ceg/core ceg/provenance/.venv/bin/python -m mypy --cache-dir=/tmp/ceg-provenance-mypy ceg/provenance/provenance
ceg/provenance/.venv/bin/python -m ruff check --no-cache ceg/provenance/provenance ceg/provenance/tests
ceg/provenance/.venv/bin/python -m ruff format --check --no-cache ceg/provenance/provenance ceg/provenance/tests
sh scripts/verify_core_ontology.sh
```

Final verified results:

- provenance pytest: **57 passed**;
- mypy: **Success, no issues**;
- Ruff lint: **passed**;
- Ruff format: **17 files already formatted**;
- full eleven-module runner: **769 passed**, including **8 integration tests**
  and **9 shared benchmark-contract tests**.

## Known Limitations and Deferred Work

- No durable adapter, concurrency contract, forward references, transactional
  unordered bulk import, or transitive lineage traversal is implemented.
- Import adapters must sort and validate histories before monotonic append.
- `ProvenanceRef` does not pin an anchor revision; a repository-wide change to
  that core type would require a separate ADR and consumer migration.
- The provenance research/performance benchmark remains staged per
  `AGENTS.md`; no unbenchmarked algorithm is guessed into the port.

## Definition-of-Done Audit

- **Owned behavior/public contracts — PASS.** Immutable histories,
  exact/latest/history queries, stale failures, and pinned derivations are
  implemented through the public port.
- **Tests/types/lint — PASS.** All module and aggregate gates are green; the
  repository runner reports 769 passing tests.
- **Provenance/failures visible — PASS.** Provenance is required; absent,
  malformed, stale, adversarial, and resource-limit outcomes remain distinct.
- **Docs/ADR current — PASS.** ADR 0012 and the resolved fix report record the
  migration and cross-module impact.
- **Dependency/scope — PASS.** Only core and stdlib are imported; no unfinished
  module was implemented.

**Conclusion:** the provenance revision repair is complete for the bounded
baseline. Remaining benchmark and durable-storage work are explicitly outside
this task.
