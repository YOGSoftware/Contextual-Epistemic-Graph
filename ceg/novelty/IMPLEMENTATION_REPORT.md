# novelty Implementation Report

## Status

**COMPLETE / READY for the bounded abstaining exact/context baseline and the
ADR 0021 version-pinned retrieval/reasoning prior-selection boundary.**

## Implemented

- Immutable `Candidate`, `Comparison`, `NoveltyActivity`, and
  `NoveltyAssessment` records with canonical IDs, exact versions, provenance,
  timezone-aware timestamps, and optional uncertainty.
- Deterministic `compare` and `assess_novelty` commands.
- Lossless `PriorSelectionActivity`, `ResolvedPrior`, `SelectionCoverage`, and
  `PriorSelection` values plus `select_priors` and
  `assess_selected_novelty` commands. Complete ranking/query/index/graph/node,
  claim/context, retrieval/resolution, and optional reasoning envelopes remain
  inspectable in the final assessment.
- Exact normalized identity, candidate-context refinement, context mismatch,
  and explicit abstention for unsupported or ambiguous semantics.
- Complete embedded context-comparison results, preserving both context
  revisions and a separate internal activity/provenance envelope. The caller
  supplies both provenance anchors so each can resolve through lineage.
- Ordered prior revision pinning, derived classification validation,
  deterministic bounded identities, replay/duplicate/stale-version policy, and
  typed malformed/adversarial/resource failures.
- Technology-neutral append/exact/history `NoveltyAssessmentRepository` port.
- Versioned benchmark corpus, shared evaluator, integration regression, ADR,
  and verifier integration.

## Files Changed

- `ceg/novelty/novelty/` — public records, commands, validation, and repository
  port.
- `ceg/novelty/tests/` — value, comparison, assessment, adversarial, and
  dependency tests.
- `ceg/novelty/pyproject.toml` — package and local test configuration.
- `benchmarks/fixtures/novelty_classification_v1.json`, manifest/evaluator,
  benchmark tests, and shared benchmark runner.
- `docs/adr/0019-novelty-classification-baseline.md`, ADR 0017,
  `docs/DEVELOPMENT.md`, repository integration tests/verifier, and this report.

## Public Interfaces

- `Candidate`
- `Comparison`, `ComparisonRelation`, `compare`
- `NoveltyActivity`, `NoveltyAssessment`, `NoveltyClass`, `assess_novelty`
- `PriorSelectionActivity`, `ResolvedPrior`, `SelectionCoverage`,
  `PriorSelection`, `select_priors`, `assess_selected_novelty`
- `NoveltyObject`, `Uncertainty`
- `NoveltyAssessmentRepository`

## Important Decisions

- The v1 classifier abstains on unequal proposition text and empty priors. It
  never turns text inequality, retrieval absence, confidence, consensus,
  credentials, or wealth into `NOVEL_CLAIM` or truth.
- Same normalized proposition + compatible scope is `DUPLICATE`; the same
  proposition in a strictly narrower candidate scope is `REFINEMENT`; distinct
  defined scopes yield `CONTEXT_MISMATCH` without implying contradiction.
- Semantic paraphrase, lemma, contradiction, approximation, and actual
  `NOVEL_CLAIM` emission remain research tasks requiring a new method version,
  comparative benchmark, and ADR.
- Duplicate prior revisions, candidate replay, and multiple revisions of one
  prior identity are rejected rather than silently choosing a stale-version
  policy.
- `NoveltyActivity.context_provenance` is a required, caller-supplied anchor
  for the nested context-comparison activity. It must differ from the outer
  activity and every input anchor; novelty never fabricates an unresolvable
  provenance reference.

## Dependency Assumptions

Production imports canonical `core`/`context` plus the allowed immutable
`retrieval` and `reasoning` contracts. It does not import graph or storage and
has no downstream, economics, governance, API, research, notebook, simulation,
or benchmark dependency. Reasoning payloads are retained in full and never
collapsed into a generic novelty score.

## Tests Added

- Candidate/envelope immutability, identity, context, untrusted text,
  provenance, timestamp, uncertainty, and resource bounds.
- Duplicate/refinement/context-mismatch/under-specified pairwise behavior,
  deterministic identities, exact revision preservation, separate provenance,
  and constructor coherence.
- Aggregate abstention, conflicting signals, ordered revisions, malformed
  arguments, replay/duplicate/stale-version attacks, resource exhaustion, and
  the regression that the baseline never emits unsupported novelty.
- Complete/empty/truncated selections, missing/stale/conflicting entity
  mappings, reasoning preservation, deterministic replay, forged coverage,
  provenance reuse, durable codec restart compatibility, and missing-codec
  failure.
- AST dependency guard, shared golden benchmark tests, and a retrieval ->
  graph entity -> ontology-backed context -> novelty -> storage round trip.

## Verification Commands

```text
cd ceg/novelty
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../core:../ontology:../context:. \
  ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../context:../graph:../retrieval:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-novelty-mypy novelty tests
../context/.venv/bin/python -m ruff check --no-cache novelty tests
../context/.venv/bin/python -m ruff format --check --no-cache novelty tests

cd ../..
sh scripts/verify_core_ontology.sh
```

## Verification Results

- Novelty unit/contract suite: **82 passed**.
- Shared corpus: **13/13** novelty outcomes, zero preservation failures;
  coverage **5/12**, abstention **7/12**, selective accuracy **1.0**, zero false
  `NOVEL_CLAIM` emissions.
- Fixed-seed benchmark: median **156.196 ms per 500 cases** (95% bootstrap
  interval 153.716-163.059 ms), 3,201.1 cases/s, 125,548 peak traced bytes.
- Mypy: **Success: no issues found in 15 source files** (one informational
  unchecked-body note, no error); Ruff lint and format: **passed**.
- Full twelve-module repository gate: **837 passed**, including twelve
  integration tests and twelve shared benchmark tests.

## Known Limitations

- The exact baseline cannot identify paraphrase, lemma, contradiction,
  approximation, or a genuinely novel claim; it abstains.
- The thirteen-case corpus is curated structural evidence, not population
  quality; only three cases exercise combined retrieval selection.
- The repository port has no concrete adapter here; storage owns adapters.

## Deferred Work

Build independently annotated semantic/retrieval coverage experiments before
proposing a new method, threshold, aggregation rule, or dependency contract.

## Contract Changes

The audit makes two pre-release corrections:
`NoveltyActivity.context_provenance` is now required. Callers must supply a
resolvable anchor distinct from the outer activity and inputs. No shared or
upstream production contract changed. ADR 0021 additionally migrates
retrieval-derived callers from manual claim conversion to `select_priors` and
`assess_selected_novelty`; explicit-prior callers remain compatible.

## Security Notes

External text is non-blank, bounded, and rejects Unicode control/format
characters. Prior counts are bounded before pairwise work. Duplicate/replayed
revisions and ambiguous multi-revision inputs are typed adversarial failures.
Activities cannot reuse input provenance; nested context comparison uses a
separate caller-supplied, resolvable provenance anchor. Missing/stale/ambiguous
claim resolution is typed, and truncation conservatively forces abstention.

## Definition-of-Done Audit

- Owned public behavior: **PASS** — public frozen records and commands.
- Tests/benchmark gates: **PASS** — 82 module tests, 13/13 novelty benchmark
  cases, and the 769-test repository gate.
- Provenance/failures visible: **PASS** — exact revision/provenance invariants
  and typed failure/abstention tests.
- Docs/ADR current: **PASS** — ADRs 0017/0019 and benchmark report.
- Dependency/scope: **PASS** — AST guard passes; declared retrieval/reasoning
  inputs are lossless without graph/storage or downstream imports.
