# ADR 0020: Conservative, Auditable Human Validation Workflow

## Status

Accepted for the bounded validation baseline on 2026-08-21.

## Context

Validation must support submission, independent review, aggregation, appeal,
and re-evaluation while preserving exact inputs and disagreement. Peer review
does not make a proposition true, and peer-prediction mechanisms rely on
assumptions while retaining alternative-equilibrium and collusion risks
[MILLER-ETAL-2005]. Source dependence can also make copied reports look like
independent corroboration [DONG-ETAL-2009]. The local contract therefore leaves
aggregation family, quorum, anonymity, reviewer-selection, and unresolved-claim
policy open until benchmarked.

The implemented upstream modules already expose immutable novelty, evidence,
provenance, and reasoning records. Validation needs to retain those records
without scalarizing their incompatible semantics or importing persistence,
reputation, economics, governance, API, AI, or security implementations.

## Decision

Validation exposes immutable `Submission`, `Assignment`, `Review`, `Outcome`,
and `Appeal` records plus a distinct `WorkflowActivity` for every transition.
All records carry stable identity, exact version, resolvable provenance, UTC
time, activity/method identity, and optional uncertainty.

- A submission retains the full novelty candidate/assessment, exact evidence
  assessments, source-dependence assessment, reasoning composites, candidate
  context, and author agent revisions. Deterministic machine pre-screening only
  emits visible flags; it never accepts/rejects truth.
- Assignment records preserve disclosed conflict categories and an explicit
  independence attestation. Authors, conflicted reviewers, and reviewers
  without that attestation are recorded as `EXCLUDED`, not silently discarded.
- A review pins its exact submission and assignment, reviewer revision,
  canonical expertise vocabulary IDs, rationale, evidence/reasoning revisions,
  categorical verdict, and optional confidence. Confidence and credentials are
  metadata, never voting weight or truth.
- The reversible v1 aggregation method accepts an explicit quorum. Only a
  quorum of unanimous non-abstaining reviews emits
  `PROCEDURALLY_SUPPORTED` or `PROCEDURALLY_REJECTED`; disagreement or mixed
  abstention is `CONTESTED`, and inadequate/all-abstaining panels are
  `ABSTAIN`. Every review, distribution count, and dissent reference remains in
  the outcome. No majority rule, score average, or semantic aggregation exists.
- Appeals must name challenged evidence and/or review procedure. Re-evaluation
  requires a newer workflow version and a fresh reviewer panel, and creates a
  new outcome referencing the exact prior outcome and appeal. History is never
  overwritten.

Every command consults an injected least-privilege `AuthorizationPort` and
resolves activity/input anchors and exact agent revisions through a narrow
`ProvenanceResolver`. The validation-owned repository port specifies
append/exact/latest/history behavior. Its non-canonical in-memory reference
uses ADR 0012 semantics: idempotent equal replay, typed tampering on conflicting
replay, monotonic versions, no delete, and bounded capacity. Durable adapters
remain owned by storage.

Existing `core` kinds are used without a taxonomy change: submissions and
appeals are proposal records, assignments/results use result identity, reviews
use review identity, outcomes use decision identity, and workflow executions
use activity identity. Prefix-separated derived digests prevent category
ambiguity. `core` remains the repository-wide value-type foundation even
though validation's domain inputs are novelty, evidence, provenance, and
reasoning.

## Benchmark decision

The CC0 synthetic `ceg-validation-procedure` v1.0.0 fixture exercises honest
unanimous support/reject panels, noisy disagreement, all-abstaining and
below-quorum panels, and disclosed conflict exclusion. Contract behavior is
reported separately from abstention/contestation and from a synthetic
delayed-truth Brier score. Runtime confidence intervals measure local execution
variability only. See `ceg/validation/BENCHMARK_REPORT.md`.

## Alternatives

- Majority truth voting: rejected because popularity is not truth and dissent
  would be erased.
- Credential-, confidence-, reputation-, or wealth-weighted truth: rejected;
  those values have different semantics and some are downstream concerns.
- Peer prediction in the baseline: deferred because truthful reporting need
  not be the uniquely focal equilibrium and collusion remains a concern
  [MILLER-ETAL-2005].
- Hidden default quorum or reviewer selection: rejected because those open
  policy decisions must be explicit and benchmarked.
- Mutation of a rejected outcome after appeal: rejected because historical
  decisions and reviews must remain auditable.

## Consequences

Validation now has a complete bounded workflow with visible failure,
abstention, conflict, provenance, authorization, dissent, and appeal semantics.
Its outcome labels are deliberately procedural and conservative. Callers must
provide authorization policy, resolvable lineage/agent records, and an explicit
quorum. The baseline does not claim that its synthetic procedural fixtures
predict real reviewer behavior or scientific correctness.

No upstream public contract changed. Downstream reputation and economics may
consume these records later but must not mutate or reinterpret them as truth.

## Research basis

CEG design decision informed by peer-prediction limitations and source
dependence [MILLER-ETAL-2005; DONG-ETAL-2009], with provenance identity aligned
to PROV-O [W3C-PROV-O-2013].

## Revisit conditions

Revisit aggregation, quorum, reviewer selection, anonymity, confidence
calibration, or fresh-reviewer rules only after licensed representative data or
pre-registered honest/noisy/colluding reviewer experiments compare alternatives.
Never allow consensus, credentials, wealth, or confidence to define truth, and
never erase review or appeal history.
