# ADR 0011: Models Record and Declared Approximation Baseline

## Status

Accepted on 2026-08-15 for the initial `models` module milestone.

## Context

CEG needs models, theories, assumptions, predictions, and validity domains
without reducing model adequacy to a global true/false flag. The models module
must consume ADR 0009's canonical identities and ontology-backed contexts while
preserving input versions and provenance. A model relationship also needs an
auditable minimal behavior before empirical comparison belongs downstream.

## Decision

`Model` and `Theory` are immutable, versioned, provenance-bearing records with
`MODEL` identities. A theory is a specialized model. `Assumption` is a
first-class record with the canonical `ASSUMPTION` identity; embedding an
assumption in a model preserves its version, provenance, uncertainty, and
optional ontology `Term`.

`Prediction` and `ValidityDomain` are embedded values. When scoped, each carries
the complete immutable `Context` record rather than a context ID. This retains
context version/provenance and the ontology `Property` and `Term` records bound
to its dimensions and definitions. A prediction may reference a claim by ID
because claims are not an allowed direct models dependency.

An `Approximation` declaration identifies an exact broader-model `(Id,
Version)` and an optional validity domain. `assess_approximation` is a
deterministic declarative baseline: under a distinct `ACTIVITY` it mirrors an
exact declaration into a versioned `RESULT`. It does not infer approximation or
empirical adequacy. No declaration and broader-version mismatch both abstain as
`UNDERSPECIFIED`; a declaration without a validity domain remains
`APPROXIMATES` but carries explicit uncertainty. A declaration targeting a
different model is `UNRELATED`.

The `ModelStore` port is append/version oriented. Its non-canonical in-memory
reference implementation retains revisions, returns the latest revision when
no version is requested, treats exact replay as idempotent, and rejects stale
appends, same-version content conflicts, and record-category changes.

## Consequences

Downstream reasoning can inspect model identity, exact revisions, declared
scope, context vocabulary, uncertainty, activity, method, time, and provenance
without reconstructing discarded inputs. Callers must construct first-class
assumptions and pass full contexts; lossy context IDs are rejected. Assessment
answers only whether a declaration exists for the exact pair, not whether the
declaration is scientifically justified.

Embedding full immutable context and ontology records duplicates their values
inside an aggregate but not their domain definitions or identities. Storage
adapters may normalize these records later while preserving the public values.

## Alternatives

- Store only context IDs: rejected because versions, provenance, dimensions,
  and vocabulary would be lost at the models boundary.
- Match approximation by stable model ID only: rejected because a declaration
  could silently apply to an unreviewed broader-model revision.
- Infer approximation from predictions or evidence: deferred to benchmarked
  reasoning/validation work; this module does not own truth decisions.
- Add canonical ID kinds for predictions and validity domains: rejected for
  this baseline because core does not define them and a cross-module taxonomy
  redesign is outside the module mission.

## Research basis

This is a CEG architecture decision. Its separation of model description,
scope, uncertainty, and provenance follows the project's contextual-epistemic
design and PROV-aligned audit contract [W3C-PROV-O-2013]. The quality of any
future inferred approximation is an open empirical question requiring the
benchmark protocol in `ceg/models/AGENTS.md`.

## Revisit conditions

Revisit embedded versus referenced contexts when a storage serialization
contract exists. Revisit relationship classes only after versioned fixtures and
benchmarks establish inference semantics. Never treat a probability, lifecycle
status, declared approximation, or model consensus as truth.
