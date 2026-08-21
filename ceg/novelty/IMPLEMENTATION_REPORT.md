# novelty Implementation Report

## Status

**COMPLETE for the bounded abstaining exact/context baseline; PARTIAL for the
declared retrieval/reasoning integration.** See `FIX_REPORT.md`.

## Implemented

- Immutable `Candidate`, `Comparison`, `NoveltyActivity`, and
  `NoveltyAssessment` records with canonical IDs, exact versions, provenance,
  timezone-aware timestamps, and optional uncertainty.
- Deterministic `compare` and `assess_novelty` commands.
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

The production baseline imports only canonical `core` and the allowed
ontology-backed `context` contract. It has no downstream, storage, economics,
governance, API, research, notebook, simulation, or benchmark dependency.

Reasoning/retrieval integration is deliberately not guessed: reasoning does not
currently synthesize a novelty relation, while retrieval rankings pin node
revisions but require graph resolution to recover exact claim revisions. The
root integration test demonstrates explicit caller-side graph/retrieval
resolution into versioned novelty candidates without adding a forbidden graph
dependency. Audit found that this manual conversion does not retain the
ranking/query/index/retrieval-activity trace in `NoveltyAssessment`; the
substantial adapter contract is documented in `FIX_REPORT.md`.

## Tests Added

- Candidate/envelope immutability, identity, context, untrusted text,
  provenance, timestamp, uncertainty, and resource bounds.
- Duplicate/refinement/context-mismatch/under-specified pairwise behavior,
  deterministic identities, exact revision preservation, separate provenance,
  and constructor coherence.
- Aggregate abstention, conflicting signals, ordered revisions, malformed
  arguments, replay/duplicate/stale-version attacks, resource exhaustion, and
  the regression that the baseline never emits unsupported novelty.
- AST dependency guard, shared golden benchmark tests, and a retrieval ->
  graph entity -> ontology-backed context -> novelty -> storage round trip.

## Verification Commands

```text
cd ceg/novelty
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=../core:../ontology:../context:. \
  ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../context ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-novelty-mypy novelty tests
../context/.venv/bin/python -m ruff check --no-cache novelty tests
../context/.venv/bin/python -m ruff format --check --no-cache novelty tests

cd ../..
sh scripts/verify_core_ontology.sh
```

## Verification Results

- Novelty unit/contract suite: **67 passed**.
- Shared corpus: **10/10** novelty outcomes, zero preservation failures;
  coverage **4/9**, abstention **5/9**, selective accuracy **1.0**, zero false
  `NOVEL_CLAIM` emissions.
- Fixed-seed benchmark: median **143.090 ms per 500 cases** (95% bootstrap
  interval 142.855-143.211 ms), 3,494.3 cases/s, 128,642 peak traced bytes.
- Mypy: **Success: no issues found in 13 source files** (one informational
  unchecked-body note, no error); Ruff lint and format: **passed**.
- Full eleven-module repository gate: **769 passed**, including eight
  integration tests and eleven shared benchmark tests.

## Known Limitations

- The exact baseline cannot identify paraphrase, lemma, contradiction,
  approximation, or a genuinely novel claim; it abstains.
- The ten-case corpus is curated structural evidence, not population quality.
- Retrieval-to-claim resolution remains caller-side because the retrieval
  ranking does not carry the graph node's entity revision and novelty may not
  import graph. The ranking/query/index/retrieval provenance is therefore not
  yet retained by a novelty assessment; see `FIX_REPORT.md`.
- The repository port has no concrete adapter here; storage owns adapters.

## Deferred Work

Build independently annotated semantic/retrieval coverage experiments before
proposing a new method, threshold, aggregation rule, or dependency contract.

## Contract Changes

The audit makes one pre-release novelty-local correction:
`NoveltyActivity.context_provenance` is now required. Callers must supply a
resolvable anchor distinct from the outer activity and inputs. No shared or
upstream production contract changed. ADR 0019 records the correction; ADR
0017 is extended only for external benchmark tooling.

## Security Notes

External text is non-blank, bounded, and rejects Unicode control/format
characters. Prior counts are bounded before pairwise work. Duplicate/replayed
revisions and ambiguous multi-revision inputs are typed adversarial failures.
Activities cannot reuse input provenance; nested context comparison uses a
separate caller-supplied, resolvable provenance anchor.

## Definition-of-Done Audit

- Owned public behavior: **PASS** — public frozen records and commands.
- Tests/benchmark gates: **PASS** — 67 module tests, 10/10 novelty benchmark
  cases, and the 769-test repository gate.
- Provenance/failures visible: **PASS** — exact revision/provenance invariants
  and typed failure/abstention tests.
- Docs/ADR current: **PASS** — ADRs 0017/0019 and benchmark report.
- Dependency/scope: **PARTIAL** — AST guard passes and no forbidden dependency
  exists, but the declared retrieval/reasoning input trace is not yet lossless.
