# ADR 0017: Versioned Cross-Module Benchmark Fixture Contract

## Status

Accepted on 2026-08-15 for the context, models, evidence, and graph bounded
baseline benchmarks. Extended on 2026-08-20 to retrieval Recall@k without a
schema or production-contract change, and again to novelty selective
classification metrics without either kind of change.

## Context

The four modules had deterministic/declarative implementations and extensive
unit tests but no loadable golden corpus satisfying their benchmark guides.
`docs/EXAMPLES.md` and `docs/E2E_SCENARIOS.md` describe shared scenarios, yet
copying them into unrelated module-specific formats would make dataset version,
license, annotation provenance, and preservation assertions drift.

Context also has a specific false-conflict risk: ADR 0008 correctly reports
different time, jurisdiction, or reference-frame values as
`CONTEXT_MISMATCH`, but a naïve downstream consumer could incorrectly translate
that relation into claim contradiction.

## Decision

External tooling under `benchmarks/` owns `ceg.benchmark.fixture.v1`, a
versioned JSON case envelope shared by context, models, evidence, graph,
retrieval, and novelty.
Each corpus declares dataset ID/version/license/task, split method, annotation
provenance, module/operation/subgroup, structured input, expected outcome,
preservation requirements, and tags. A manifest pins each immutable corpus by
SHA-256. The stdlib loader validates schema/module/version/checksum/identity,
bounds corpus size, and deep-freezes loaded JSON.

Module evaluators construct only public domain values and call only public
module behavior. Production modules never import benchmark code or fixtures.
Golden tests require exact outcome conformance and zero boundary-preservation
failures. The benchmark publishes accuracy, abstention, subgroup accuracy,
failure analysis, resource cost, throughput, fixed seeds, and a bootstrap
interval for median latency.

Retrieval cases additionally carry curated relevance judgments, expected
candidate order/scores, and Recall@k. Quality reporting separates fixture
contract conformance from actual mean/perfect recall and false-negative empty
results. A resource-limit fixture must remain a typed software failure rather
than being counted as epistemic abstention. Retrieval match scores are lexical
overlap, so probability calibration is not applicable and no score is treated
as truth or confidence.

Novelty cases additionally carry curated reference classes distinct from the
frozen baseline outcome. Quality reporting separates contract conformance from
coverage, abstention, selective accuracy on resolved cases, and false
`NOVEL_CLAIM` emissions. Typed resource failure is not abstention. Because the
baseline has no probability/confidence output, calibration is not applicable.

Context scoring separates:

1. baseline relation conformance to ADR 0008; and
2. `naive_false_conflict_risk`, which flags a non-conflicting claim-pair oracle
   when a consumer might wrongly treat `CONTEXT_MISMATCH` as contradiction.

The second metric is a downstream misuse sentinel, not a request to relabel
distinct contexts as `COMPATIBLE` and not evidence that either claim is false.

## Migration and impact

This adds a benchmark contract only. No production public interface, identity
taxonomy, persistence schema, or dependency direction changes. The repository
verification runner now executes benchmark contract/golden smoke tests and
type/lint/format checks; the full repeated benchmark remains an explicit
developer/research command.

## Alternatives

- Duplicate ad hoc fixtures per module: rejected because version/license and
  preservation semantics would drift.
- Import benchmark helpers into production: rejected by the root dependency
  rules.
- Change context comparison to hide distinct scopes: rejected because it would
  erase applicability differences instead of preventing downstream misuse.
- Treat curated-case accuracy as population validity: rejected; the reports
  identify these as exhaustive structural conformance cases, not sampled
  real-world estimates.

## Research basis

CEG architecture decision based on the repository's scenario/benchmark
requirements and the existing contextual/evidence/model/graph decisions
[W3C-PROV-O-2013; DONG-ETAL-2009].

## Revisit conditions

Version the schema when a new module cannot express its inputs/outcomes without
loss, when external annotated corpora add train/validation/test splits, or when
confidence intervals must model sampling rather than runtime variability.
Never weaken checksum pinning, provenance/version preservation, explicit
abstention, or production/benchmark dependency separation.
