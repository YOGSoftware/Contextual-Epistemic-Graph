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
