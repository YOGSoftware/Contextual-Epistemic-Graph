# Provenance Anchor Resolution Fix Report

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0009.** `ProvenanceAnchor` owns
`PROVENANCE` IDs, the lineage port appends/resolves anchors, roots have an
explicit `parent=None` rule, non-roots require recorded parents, and appended
records require resolvable anchors.

## Problem

Every provenance record and upstream module object requires a `ProvenanceRef`
to an `IdKind.PROVENANCE` ID, but `LineageStore` cannot append or retrieve a
record with that kind. Its four record types all require `ENTITY` IDs. Audit
anchors therefore cannot be resolved and root/bootstrap provenance is undefined.

## Root cause

`core.ProvenanceRef` was introduced before the provenance record/store contract.
The provenance baseline modeled PROV entities/activities/agents/derivations but
did not model the record/event addressed by a `ProvenanceRef`, producing a
circular self-provenance requirement with no root rule.

## Required fix

Design an ADR-backed provenance-anchor/event record and lookup/append port, plus
an explicit bootstrap rule (for example a signed genesis/import event or an
optional parent only on root records). Align activity identity with the core ID
taxonomy repair. Do not weaken `ProvenanceRef` to an unvalidated string or make
provenance own concrete persistence.

## Affected modules/interfaces

`core.ProvenanceRef` and ID taxonomy; `ProvenanceRecord`; `LineageStore`;
ontology `ValidationActivity`/`ValidationResult`; context
`ComparisonActivity`/`CompatibilityResult`; future evidence, validation,
storage, and API adapters.

## Tests required

- Every non-root `ProvenanceRef` resolves through the lineage port.
- Root/bootstrap records follow one explicit, testable rule.
- Missing/dangling/cyclic/tampered anchors produce typed failures.
- Ontology validation and context comparison activities round-trip through the
  provenance activity/event contract.
- Append-only replay, collision, capacity, and all four-module gates pass.

## Definition of done

All emitted provenance references are resolvable or explicitly valid roots;
activity/event identities are canonical across modules; append-only and typed
failure semantics remain intact; ADR, migration, unit, and integration tests
are complete.

---

# Resolved Fix: Versioned Lineage Revisions

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0012.** The lineage port and reference store now
retain immutable `(Id, Version)` histories, expose separate exact/latest/history
queries, reject stale appends with `StaleVersionError`, and require derivations
to pin exact entity/activity revisions.

Resolution evidence: 57 provenance tests and 4 six-module integration tests
pass, including two-revision histories, exact/latest queries, stale rejection,
same-revision tamper detection, and derivations pinned to non-latest ontology
activity/entity revisions. The complete repository runner reports 390 passing
tests with mypy and Ruff gates green. Revision-time anchor re-parenting is also
cycle-checked so immutable history cannot introduce a cyclic latest-parent view.

## Problem

`ProvenanceEntity`, `Activity`, `AgentRef`, `Derivation`, and
`ProvenanceAnchor` carry `Version`, but `InMemoryLineageStore` keys each table
only by `Id`. Appending the same stable ID at a newer version is classified as
tampering instead of preserving the new immutable revision. Point lookups and
derivation references also cannot select or expose an exact record revision.

## Root cause

ADR 0007 chose immutable-by-ID replay semantics before the repository clarified
whether stable identity and revision identity are distinct. The record envelope
later retained `Version`, but the port and reference indexes were not migrated
to `(Id, Version)` keys or explicit latest/history queries.

## Required fix

Record an ADR choosing version semantics for lineage records and references.
Migrate `LineageStore` and `InMemoryLineageStore` to retain immutable revision
history, define exact/latest lookup behavior and stale-version policy, and
decide whether `Derivation.derived`, `used`, and `activity` pin exact versions.
Provide a migration path for the current ID-only port. Do not silently
reinterpret existing references or overwrite history.

## Affected modules/interfaces

- `provenance.LineageStore`, `InMemoryLineageStore`, all lineage records, and
  `Derivation` references.
- `core.Version` and `ProvenanceRef` semantics (consumer only; avoid changing
  them unless the ADR proves necessary).
- Evidence/validation/storage consumers that resolve provenance or activity
  records.

## Tests required

- Append versions 1 and 2 under one stable ID and retrieve both exactly.
- Latest lookup returns version 2 without deleting version 1.
- Same ID/version equal replay is idempotent; conflicting content is tampering.
- Stale append behavior is explicit and typed.
- Derivations resolve the intended entity/activity revisions.
- Anchor resolution, capacity, cross-category collision, and all six-module
  integration gates continue to pass.

## Definition of done

The port, reference store, records, ADR, and migration consistently distinguish
stable identity from immutable revision identity; all revisions remain
auditable; derivation targets are unambiguous; unit/type/lint/integration gates
pass; implementation reports no longer claim ID-only storage is versioned.
