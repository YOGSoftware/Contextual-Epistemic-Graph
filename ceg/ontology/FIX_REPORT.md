# Ontology Validation Contract Fix Report

## Resolution status

**RESOLVED on 2026-08-14 and hardened on 2026-08-20.** The contract described
below is implemented and covered by unit, adversarial, resource-limit, and
`core` integration tests. The audit hardening pairs every optional context ID
with its exact `Version`. The breaking migration and downstream impact are
recorded in `docs/adr/0006-ontology-validation-boundary.md`.

## Problem

`validate_shape` does not preserve the identity, version, context, or provenance
of the data it validates. It receives an anonymous mapping keyed by raw strings,
and `ValidationResult` records only the shape ID. The result reuses the shape's
provenance and timestamp, while its ID is derived only from shape ID and outcome.

This allows different validation subjects with the same outcome to collapse to
the same result identity and makes the audit record unable to identify its
actual input or validation activity.

## Root cause

The initial bounded implementation modeled shape definitions carefully but
introduced validation behavior before a canonical validation-subject or
provenance-activity contract existed. To remain deterministic without the
`provenance` module, it borrowed the shape's audit envelope. The convenience
input `Mapping[str, tuple[object, ...]]` also strips canonical `Id.kind` during
property lookup.

## Required fix

Design a focused, versioned validation-input contract that:

- identifies the validation subject with a canonical `core.Id` and version;
- preserves or explicitly references the exact applicable context revision;
- keys properties by canonical ontology/core identity rather than raw `.value`;
- records the validation method/schema version;
- supplies a provenance reference and timestamp for the validation activity,
  distinct from the shape's provenance;
- makes result identity depend on the validation activity or complete immutable
  input identity, not merely shape and outcome;
- represents violations as typed records carrying constraint/property identity
  and an error code, leaving messages as presentation data;
- defines bounded cardinality/text/output limits and typed resource failures.

Do not make ontology own storage or implement the future provenance module.
Use a port/value contract that provenance and storage adapters can satisfy.
Document the cross-module decision and impact before changing the public API.

## Affected modules and interfaces

- `ontology`: `validate_shape`, `ValidationResult`, likely a new validation
  subject/request and typed violation value.
- `core`: consume existing `Id`, `Version`, `Versioned` and `ProvenanceRef`;
  avoid changing core unless the contract proves a genuinely shared type is
  missing.
- Future `graph`, `evidence`, `provenance`, `storage`, and `api` consumers.
- `docs/MODULE_MAP.md`, relevant design docs, and a new ADR/impact note.

## Tests required

- Two different subjects producing PASS must have distinguishable result or
  activity identities.
- Revalidating the same immutable subject under the defined idempotency rule
  must behave deterministically.
- Property IDs with equal `.value` and different kinds must not collide.
- Subject ID/version, context ID/version, method version, provenance, and timestamp must
  survive into the result.
- Shape provenance and validation-activity provenance must remain distinct.
- Structured violations must identify the exact property and constraint.
- Missing provenance, stale versions, malformed property IDs, oversized input,
  and unsupported semantics must produce the documented typed failures or
  abstention.
- Existing PASS/FAIL/UNKNOWN and `core` integration tests must continue to pass.

## Definition of done

- The public contract identifies every input and audit field required by the
  root CEG invariants without importing downstream modules.
- An ADR/impact note records the boundary change and migration approach.
- Unit, cross-module contract, adversarial, collision, and resource-limit tests
  pass.
- Core and ontology pytest, mypy, Ruff check, and Ruff format gates pass from a
  documented repository-level command or runner.
- Implementation and design documentation match the final contract.
