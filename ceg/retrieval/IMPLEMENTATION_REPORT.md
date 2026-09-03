# retrieval Implementation Report

## Status

**COMPLETE / READY for the bounded lexical baseline.** The module is
implemented with immutable, versioned, provenance-bearing
value types (Query, Candidate, Ranking, IndexVersion) plus a deterministic
lexical candidate-recall baseline (`retrieve` returning a `Ranking` under a
`RetrievalActivity`) with unit, invariant, edge, failure/adversarial,
dependency-boundary, and core/graph-integration tests. ADR 0018 records the
baseline decision and the core IdKind extension. ADR 0017 now adds a
checksum-pinned, versioned CC0 relevance corpus, Recall@k/error metrics,
reproducible performance measurements, and boundary-preservation regressions.

## Implemented

- `RetrievalObject` — shared immutable envelope enforcing identity (core `Id`),
  version (`Version`), provenance (`ProvenanceRef`, required), timestamp, and
  optional `Uncertainty` on every retrieval record and result.
- `Uncertainty` — optional explicit unresolved-reason note; validated non-empty,
  length-bounded.
- `Query` — typed candidate-retrieval query (lexical `terms` + bounded
  `max_candidates`); QUERY-kind Id; distinct from the graph module's traversal
  `Query`.
- `Candidate` — recalled graph node pinned to its exact revision and source
  provenance, plus its paired optional entity `Id`/`Version`, with a recall
  match `score` (fraction of query terms matched) and
  unique, canonically sorted normalized `matched_terms`; CANDIDATE-kind Id. A
  recalled candidate has a positive score; the score is never a truth verdict.
- `IndexVersion` — the derived, reproducible, non-canonical index a recall ran
  over (graph revision + term/node counts), content-addressed over its
  term->node mapping; INDEX_VERSION-kind Id.
- `Ranking` — the ordered result (query/query-version, graph/graph-version and
  provenance, `IndexVersion`, ordered `Candidate` records, requested candidate
  limit, pre-limit total matches, activity Id + method); RANKING-kind
  Id. Candidates are canonically ordered by score descending, then node Id value
  ascending, and nested index/candidate version and provenance envelopes must
  match the ranking activity envelope.
- `RetrievalActivity` / `retrieve` — deterministic lexical candidate recall:
  normalize query terms and node label tokens identically (lowercase; labels
  split on non-alphanumeric runs), recall nodes matching at least one term,
  score by fraction matched, order deterministically, cap at `max_candidates`.
  Empty candidate set is a valid abstention; resource exhaustion is a typed
  `ResourceLimitError`, never silence.
- Dependency-boundary contract test scanning package imports (`core`,
  `ontology`, `graph`, and stdlib only).

## Files Changed

- `ceg/core/core/ids.py` — added `CANDIDATE`, `RANKING`, `INDEX_VERSION`
  IdKinds (necessary, backward-compatible contract extension; impact note in
  ADR 0018).
- `ceg/retrieval/retrieval/__init__.py` — package exports and `__all__`.
- `ceg/retrieval/retrieval/object.py` — `RetrievalObject` envelope.
- `ceg/retrieval/retrieval/uncertainty.py` — `Uncertainty`.
- `ceg/retrieval/retrieval/query.py` — `Query`.
- `ceg/retrieval/retrieval/candidate.py` — `Candidate`.
- `ceg/retrieval/retrieval/index.py` — `IndexVersion`.
- `ceg/retrieval/retrieval/ranking.py` — `Ranking`.
- `ceg/retrieval/retrieval/retrieve.py` — `RetrievalActivity`, `retrieve`.
- `ceg/retrieval/tests/` — `conftest.py`, `test_query.py`, `test_candidate.py`,
  `test_index.py`, `test_ranking.py`, `test_retrieve.py`,
  `test_core_integration.py`, `test_dependencies.py`.
- `ceg/retrieval/pyproject.toml` — package metadata and pytest config
  (`pythonpath` includes `.`, `../core`, `../ontology`, `../graph`).
- `scripts/verify_core_ontology.sh` — added a retrieval gate block to the
  repository verification runner.
- `docs/adr/0018-retrieval-candidate-recall-baseline.md` — records the baseline
  decision and the core IdKind extension (docs/ADR current).
- `benchmarks/fixtures/retrieval_recall_v1.json`, shared evaluator/manifest, and
  `tests/benchmarks/` — versioned relevance judgments, Recall@k, typed resource
  failure, deterministic replay, and preservation smoke gates.
- `ceg/retrieval/BENCHMARK_REPORT.md` — dataset, metrics, runtime confidence
  interval, resource cost, subgroups, errors, and limitations.

## Public Interfaces

Exported from `retrieval` (`__init__.py` `__all__`):

- `RetrievalObject(id, version, provenance, timestamp=None, uncertainty=None)`.
- `Uncertainty(reason)`.
- `Query(id, version, provenance, *, terms, max_candidates, timestamp=None,
  uncertainty=None)`.
- `Candidate(id, version, provenance, *, node, node_version, node_provenance,
  score, matched_terms, entity=None, entity_version=None, timestamp=None,
  uncertainty=None)`.
- `IndexVersion(id, version, provenance, *, graph, graph_version, term_count,
  node_count, timestamp=None, uncertainty=None)`.
- `Ranking(id, version, provenance, *, query, query_version, graph,
  graph_version, graph_provenance, index, candidates, candidate_limit,
  total_matches, activity, method, timestamp=None, uncertainty=None)`.
- `RetrievalActivity(id, version, provenance, *, method, timestamp=None,
  uncertainty=None)`.
- `retrieve(graph: Graph, query: Query, activity: RetrievalActivity)
  -> Ranking`.

Every value is a frozen dataclass (`kw_only=True` subclasses), carrying identity,
version, provenance, timestamp, and optional uncertainty.

## Important Decisions

- **Value-type discipline**: retrieval holds immutable, versioned, auditable
  semantic value records; no persistence/storage in retrieval (storage module
  owns adapters) and no business logic in core.
- **Core IdKind extension (contract change)**: `CANDIDATE`, `RANKING`,
  `INDEX_VERSION` added to `core.IdKind` because the enum is documented to cover
  domain objects across the module map and retrieval's were absent.
  Backward-compatible; recorded as an impact note in ADR 0018 with the retrieval
  core-integration test.
- **Lexical recall baseline**: deterministic candidate recall over graph node
  labels with identical term/label normalization (lowercase, tokenized on
  non-alphanumeric runs); terms must be single tokens and duplicate normalized
  terms are deduplicated before scoring. The score is the fraction of query
  terms matched. Semantic/graph/citation/hybrid adapters and aggregation remain
  open benchmark decisions (ROADMAP phase 2), documented rather than guessed.
- **Score is recall, not truth**: the candidate score is a match score, never a
  truth verdict, confidence, or credibility (AI_ARCHITECTURE.md: retrieval finds
  candidates; task modules classify them). A candidate referencing a CLAIM does
  not mark the claim accepted.
- **Abstention over guessing**: an empty candidate set is a legitimate result
  (not an error), and resource exhaustion is a typed `ResourceLimitError`, never
  silence ("unknown is valid").
- **Auditable identities**: derived index/candidate/ranking Ids are bounded
  sha256 digests binding activity + input graph/query revisions, so distinct
  recalls never collapse and long Ids cannot overflow the core limit (DoS
  guard). The index is content-addressed over its term->node mapping so
  reproducing it from the same graph revision yields the same identity.
- **Distinct activity**: `RetrievalActivity` carries method/version/
  provenance/time and must not share an input's provenance reference (audit
  boundary).
- **Canonical ranking**: candidates are ordered by score descending, then node
  Id value ascending; the `Ranking` constructor enforces this order, unique
  candidate/node identities, and that its `IndexVersion` names the same graph
  revision.
- **External text untrusted**: query terms and labels are validated
  (non-empty str) and length-bounded; a query term that normalizes to empty is a
  typed failure; resource limits (terms, candidates, index size) guard
  denial-of-service.

## Dependency Assumptions

- Consumes `core`, `ontology`, and `graph` as documented by `docs/MODULE_MAP.md`
  (graph --> retrieval, ontology --> retrieval). No forbidden downstream,
  economics, governance, storage, API, research, notebook, or simulation imports
  — enforced by `test_dependencies.py`.
- The baseline consumes graph `Graph`/`Node` records and core value types;
  ontology is an allowed upstream (used for Term relations on graph edges in the
  integration test) but the baseline itself does not require it. The core
  IdKind extension is the only cross-module contract change and is recorded in
  ADR 0018.
- Results are consumed by novelty and AI. ADR 0021's novelty selection consumes
  the exact node/entity/source and coverage fields without importing graph.
  ADR 0023's AI proposal boundary consumes the exact ranking and cited
  candidates without treating reachability as entailment. The upstream
  graph-to-retrieval boundary, durable selection-trace round trip, and AI
  citation boundary are covered by repository integration tests.
- Verification reuses the `context` module venv (which has pytest/mypy/ruff and
  resolves `core`/`ontology`/`graph` on `pythonpath`), following the
  `graph`-module precedent in `scripts/verify_core_ontology.sh`.

## Tests Added

- `test_query.py`, `test_candidate.py`, `test_index.py`, `test_ranking.py` —
  value-type invariants: normal construction, malformed (empty/non-str, wrong Id
  kinds, non-version, out-of-range score), adversarial (oversized terms/counts,
  bool fields), missing provenance, immutability, and canonical ranking order.
- `test_retrieve.py` — baseline behavior (recall, fraction scoring, deterministic
  ordering/tiebreak, max_candidates bound, empty-set abstention, normalization,
  paraphrase edge case from EXAMPLES.md), determinism, identity binding
  (activity/query/graph revisions, content-addressed index), envelope coherence,
  failures (wrong types, shared provenance, whitespace-only term), and
  adversarial large-graph candidate bound. Normalization edge cases: duplicate
  normalized terms are deduplicated, punctuation terms normalize to label
  tokens, multi-word / punctuation-only terms are typed failures.
- `test_core_integration.py` — cross-module contract with core (canonical
  IdKinds, Versioned envelope, typed failures), ontology (Term edge relations),
  and graph (Graph/Node records; recall of nodes referencing CLAIM entities is
  not a truth verdict), plus a downstream-import guard.
- `test_dependencies.py` — dependency-boundary import scan.
- Root integration regression — exact graph/node/entity/query revisions and
  the retrieval activity provenance survive ranking construction and an
  immutable storage-record round trip.

## Verification Commands

Run from `ceg/retrieval` using the shared `context` venv (per-module gate
pattern in `scripts/verify_core_ontology.sh`):

```text
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../graph ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-retrieval-mypy retrieval tests
../context/.venv/bin/python -m ruff check --no-cache retrieval tests
../context/.venv/bin/python -m ruff format --check --no-cache retrieval tests
```

The repository runner `scripts/verify_core_ontology.sh` now includes the
retrieval gate.

## Verification Results

- `pytest`: **95 passed** (unit, invariant, edge, failure/adversarial,
  dependency-boundary, core/graph/ontology-integration, normalization edge
  cases).
- `mypy`: **Success: no issues found in 16 source files**.
- `ruff check`: **All checks passed**.
- `ruff format --check`: **16 files already formatted**.
- Core gate after the IdKind extension: **68 passed**, mypy clean.
- Shared retrieval benchmark: **9/9** fixture outcomes, zero preservation
  failures; seven judged queries have mean Recall@k **0.7381** and perfect
  recall **4/7**.
- Fixed-seed performance: median **119.258 ms per 500 cases** (95% bootstrap
  interval 119.045-119.345 ms), 4,192.6 cases/s, 306,659 peak traced bytes.
- Twelve-module repository gate: **837 passed**, including twelve integration
  tests and twelve shared benchmark-contract tests.

## Known Limitations

- The nine-case corpus is curated structural evidence, not a representative
  query population. Mean Recall@k is 0.7381; morphology (0.5), semantic
  paraphrase (0), and candidate truncation (2/3) are measured limitations, not
  hidden contract errors.
- Recall matches exact normalized tokens; substring variants (e.g. "africa" vs
  "african") do not match, and multi-word query terms are a typed failure rather
  than a silent abstention, consistent with the documented single-token
  baseline.
- External text (query terms, labels) is length-bounded and validated but does
  not reject control/format characters the way core `Id` does (a hardening
  consistency gap, consistent with sibling modules).
- `RetrievalObject.timestamp` accepts naive datetimes while `_now()` produces
  aware UTC, so mixed-awareness is possible (consistent with siblings).

## Deferred Work

- Representative external relevance judgments and comparative experiments for
  morphology-aware, semantic, graph, citation, or hybrid adapters. The current
  benchmark opens that research question but does not select an implementation.
- Broader task-specific retrieval adapters remain deferred. ADR 0021 implements
  the lossless novelty prior trace, and ADR 0023 implements the bounded AI
  citation/reachability consumer without changing lexical recall semantics.
- Control-character rejection for external text; naive-timestamp rejection.

## Contract Changes

- `core.IdKind` extended with `CANDIDATE`, `RANKING`, `INDEX_VERSION`
  (backward-compatible enum extension). This is the impact-noted cross-module
  contract change, recorded in `docs/adr/0018-retrieval-candidate-recall-baseline.md`
  per retrieval AGENTS.md ("Contract changes require an impact note before code
  changes"). Core tests remain green; the retrieval core-integration test covers
  the new kinds.
- No downstream interface changed during this audit. The lexical recall
  baseline remains the documented decision in ADR 0018; any additive entity or
  prior-trace contract requires an ADR and migration evidence.

## Security Notes

- All external text treated as untrusted: validated (non-empty str) and
  length-bounded; resource limits (query terms, candidate bound, index size)
  guard denial-of-service, including large-graph recall.
- The derived index/candidate/ranking Ids use bounded sha256 digests over
  immutable inputs (no secrets), preventing id-length overflow and result-identity
  collision for long/adversarial ids.
- Dependency-boundary test enforces no forbidden imports; provenance is required
  on every record and result (missing provenance is a typed failure). Adversarial
  cases covered: wrong types, wrong Id kinds, bool fields, out-of-range scores,
  oversized inputs, shared provenance, duplicate identities, non-canonical order,
  whitespace-only terms.

## Definition-of-Done Audit

Per `ceg/retrieval/AGENTS.md` Definition of Done:

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | All domain objects exported via `__init__.py` `__all__`; `retrieve` returns `Ranking`; 95 tests pass |
| Tests pass | PASS | 95 module tests plus root graph/retrieval/storage, novelty-selection, and AI integration regressions; type/lint/format gates pass |
| Benchmark gates pass | PASS | `ceg-retrieval-recall` v1.0.0: 9 cases, 7 judged queries, Recall@k/error/subgroup analysis, typed resource failure, runtime CI, resource cost, and fixed seed |
| Provenance/failures are visible | PASS | `RetrievalObject` requires `ProvenanceRef` (`MissingProvenanceError`); typed failures `MalformedInputError`/`ResourceLimitError`; `Uncertainty` on abstention; activities carry method/version/provenance/time |
| docs/ADR are current | PASS | ADR 0018 records retrieval semantics and the core IdKind extension |
| No forbidden dependency or cross-module redesign | PASS | `test_dependencies.py` import scan green; only core + ontology + graph + stdlib imported; no downstream/economics/storage; the core IdKind change is a documented, backward-compatible extension, not a redesign |

Overall Definition of Done: **PASS** for the bounded lexical baseline. The
benchmark explicitly exposes weak morphology/paraphrase/candidate-cap recall
and does not present fixture conformance or lexical score as semantic adequacy,
probability, confidence, or truth.
