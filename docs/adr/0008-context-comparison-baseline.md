# ADR 0008: Context Comparison Baseline

ADR 0009 extends this baseline by binding dimensions/definitions to canonical
ontology `Property`/`Term` records and migrating activities/results to canonical
ID kinds. Equal labels never imply vocabulary identity.

## Context
Two structured contexts must be classified for downstream reasoning, novelty, and
validation: are they jointly scoped? Classification must abstain rather than
guess when the evidence is under-specified, and must stay auditable (provenance,
version, activity, identity).

## Decision
`compare_contexts` is a deterministic equality baseline over immutable
`Context` inputs, returning a `CompatibilityResult` with one relation:

- `COMPATIBLE`: every shared applicability axis agrees; disjoint extra axes are
  treated as an ambiguous overlap and reported `COMPATIBLE` (documented
  baseline).
- `REFINEMENT`: one context is a strict narrower applicability of the other; the
  narrower context is named in `refinement`.
- `CONTEXT_MISMATCH`: every differing shared axis is interpretable (a
  `Definition` present on at least one side); the contexts are not jointly
  scoped, and the differing keys are carried for downstream.
- `UNDERSPECIFIED`: any differing shared axis lacks a `Definition` on both
  sides, or a context has no applicability dimensions; the comparator abstains.

The result preserves both compared context IDs and versions. Its identity binds
the activity ID/version and both context kinds/IDs/versions via a bounded stable digest,
so revisions and distinct comparisons never collapse to one ID and long IDs
cannot overflow the core limit. Abstention is never equated with a truth
verdict ("unknown is valid").

## Alternatives
Per-axis tolerance tables (e.g. time/jurisdiction treated as compatible) were
rejected as guessing semantics; whether a specific axis tolerates differing
values is a downstream reasoning/novelty question and an open benchmark target.

## Consequences
Differing shared axes are reported as `CONTEXT_MISMATCH` at the context level;
versioned-claim compatibility across time/jurisdiction is left to downstream
modules. Abstention (`UNDERSPECIFIED`) requires downstream to handle unknown.

## Research basis
CEG baseline decision; the EXAMPLES.md cases (context refinement, apparent
contradiction, legal jurisdiction, temporal change) are benchmark targets, not
established fact.

## Revisit conditions
A benchmark (EXAMPLES.md) shows the equality baseline misclassifies compatible
versioned claims; then per-axis tolerance and aggregation become open decisions.
