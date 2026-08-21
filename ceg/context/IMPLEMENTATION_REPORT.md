# Context Module Implementation Report

## Status

Implemented to the current milestone: immutable, versioned, provenance-bearing
value types (Context, Dimension, Definition, Uncertainty, ContextObject) plus a
deterministic context-comparison baseline (`compare_contexts` returning
`CompatibilityResult` under a distinct `ComparisonActivity`), with unit,
invariant, edge, failure/adversarial, dependency-boundary, and core-integration
tests. The checksum-pinned fixture corpus, false-conflict sentinel, shared
benchmark contract, reproducibility tests, and benchmark report complete the
bounded milestone under ADR 0017.

## Implemented

- `ContextObject` — shared immutable envelope enforcing identity (core `Id`),
  version (`Version`), provenance (`ProvenanceRef`, required), timestamp, and
  optional `Uncertainty` on every context record and result.
- `Uncertainty` — optional explicit unresolved-reason note; validated non-empty,
  length-bounded.
- `Dimension` — one structured applicability axis carrying a canonical,
  versioned, provenance-bearing ontology `Property`, a value, and optional
  `Definition`.
- `Definition` — explicit clarification carrying a canonical ontology `Term`,
  text, and optional framework attribution.
- `Context` — immutable record of applicability conditions (`dimensions` tuple,
  optional `label`); unique dimension keys, bounded cardinality, CONTEXT-kind Id.
- `ContextRelation` — `COMPATIBLE` / `REFINEMENT` / `CONTEXT_MISMATCH` /
  `UNDERSPECIFIED` (UNKNOWN reserved, never emitted).
- `ComparisonActivity` — distinct auditable activity carrying
  method/version/provenance/time.
- `CompatibilityResult` — auditable outcome naming both contexts, the relation,
  both input versions, differing keys (`mismatched`), the narrower context
  (`refinement`), the activity, and the method.
- `compare_contexts(left, right, activity)` — deterministic equality baseline
  over immutable inputs; abstains (UNDERSPECIFIED) rather than guessing.
- Dependency-boundary contract test scanning package imports (`core`,
  `ontology`, and stdlib only).

## Files Changed

- `ceg/context/context/__init__.py` — package exports and `__all__`.
- `ceg/context/context/object.py` — `ContextObject` envelope.
- `ceg/context/context/uncertainty.py` — `Uncertainty`.
- `ceg/context/context/dimension.py` — `Dimension`.
- `ceg/context/context/definition.py` — `Definition`.
- `ceg/context/context/context_.py` — `Context`.
- `ceg/context/context/comparison.py` — `ContextRelation`, `ComparisonActivity`,
  `CompatibilityResult`, `compare_contexts`.
- `ceg/context/tests/` — `conftest.py`, `test_dimension.py`, `test_definition.py`,
  `test_context.py`, `test_uncertainty.py`, `test_comparison.py`,
  `test_core_integration.py`, `test_dependencies.py`.
- `ceg/context/pyproject.toml` — package metadata and pytest config
  (`pythonpath` includes `.` and `../core`).
- `docs/adr/0008-context-comparison-baseline.md` — records the comparison
  baseline decision (docs/ADR current for context).

## Public Interfaces

Exported from `context` (`__init__.py` `__all__`):

- `ContextObject(id, version, provenance, timestamp=None, uncertainty=None)`.
- `Uncertainty(reason)`.
- `Dimension(property: ontology.Property, value, definition=None)`.
- `Definition(term: ontology.Term, text, framework=None)`.
- `Context(id, version, provenance, *, dimensions, label=None, timestamp=None,
  uncertainty=None)`.
- `ContextRelation` enum (`COMPATIBLE`, `REFINEMENT`, `CONTEXT_MISMATCH`,
  `UNDERSPECIFIED`).
- `ComparisonActivity(id, method, version, provenance, timestamp=None,
  uncertainty=None)`.
- `CompatibilityResult(id, left, left_version, right, right_version, relation,
  mismatched=(), refinement=None, activity, method, version, provenance,
  timestamp=None, uncertainty=None)`.
- `compare_contexts(left: Context, right: Context, activity: ComparisonActivity)
  -> CompatibilityResult`.

Every value is a frozen dataclass (`kw_only=True` subclasses), carrying
identity, version, provenance, timestamp, and optional uncertainty.

## Important Decisions

- **Value-type discipline**: context holds immutable, versioned, auditable
  semantic value records; no business logic in core and no storage/persistence
  in context (storage module owns adapters).
- **Canonical vocabulary binding**: dimensions align by ontology property ID
  and version, never by label. Equal labels with different IDs and differing
  property versions abstain as `UNDERSPECIFIED`; ontology mappings are not
  silently applied.
- **Deterministic equality baseline**: classification is deterministic over
  immutable inputs; the result carries `mismatched` keys so downstream can
  decide per-axis tolerance. The benchmark now quantifies naïve downstream
  false-conflict risk without erasing distinct scopes.
- **Abstention over guessing**: any differing shared axis lacking a `Definition`
  on both sides, or an empty-dimension context, yields `UNDERSPECIFIED` — never
  a truth verdict ("unknown is valid"). `CONTEXT_MISMATCH` requires *every*
  differing shared axis to be interpretable (`all(...)` aggregation).
- **Auditable result identity**: the result ID binds the activity ID/version and both
  compared context kinds, IDs, and versions via a bounded stable sha256 digest,
  so distinct revisions/comparisons never collapse and long context IDs cannot
  overflow the core ID length limit (DoS guard).
- **Distinct activity**: a `ComparisonActivity` carries method/version/
  provenance/time and must not share a compared context's provenance reference
  (audit boundary).
- **Ambiguous overlap**: when both contexts add distinct axes but agree on all
  shared axes, the result is `COMPATIBLE` (documented baseline decision).
- **External text untrusted**: all external strings validated (non-empty str)
  and length-bounded; resource limits on dimensions, labels, uncertainty
  reasons, and mismatched keys guard against denial-of-service.

## Dependency Assumptions

- Consumes `core` and `ontology` as documented by `docs/MODULE_MAP.md`.
  No forbidden downstream, economics, governance, storage, API, research,
  notebook, or simulation imports — enforced by `test_dependencies.py`.
- Results are consumed by reasoning and will be consumed by novelty and
  validation; no cross-module contract change was made.

## Tests Added

- `test_dimension.py`, `test_definition.py`, `test_context.py`,
  `test_uncertainty.py` — value-type invariants: normal construction, malformed
  (empty/non-str), adversarial (wrong types), resource-limit, immutability.
- `test_comparison.py` — comparison behavior: COMPATIBLE / REFINEMENT /
  CONTEXT_MISMATCH / UNDERSPECIFIED relations, EXAMPLES.md cases (apparent
  contradiction, legal jurisdiction, temporal change, context refinement),
  determinism, result identity from activity/pair/orientation, bounded id for
  long inputs, malformed/adversarial failure boundary (wrong types, shared
  provenance, wrong Id kinds, empty mismatched keys, wrong refinement kind),
  and regression tests for review-found defects.
- `test_core_integration.py` — cross-module contract with core: canonical core
  types preserved, typed failures propagate, comparison preserves envelope.
- `test_dependencies.py` — dependency-boundary import scan.

## Verification Commands

```text
cd ceg/context
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core .venv/bin/python -m mypy --cache-dir=/tmp/ceg-context-mypy context/ tests/
.venv/bin/python -m ruff check --no-cache context/ tests/
.venv/bin/python -m ruff format --check --no-cache context/ tests/
```

The repository runner `scripts/verify_core_ontology.sh` now executes these
context gates plus every other completed module and the eleven-module integration
contract.

## Verification Results

- `pytest`: **64 passed** after the integration audit (unit, invariant, edge, failure/adversarial,
  dependency-boundary, core-integration).
- `mypy`: **Success: no issues found in 15 source files**.
- `ruff check`: **All checks passed** (12 issues fixed: unused imports F401,
  import/`__all__` sorting I001/RUF022, blind-exception assertions B017).
- `ruff format --check`: **15 files already formatted**.

## Known Limitations

- The CC0 v1 corpus is a small curated structural benchmark, not a population
  sample. It reports 12/12 contract conformance and a 3/7 naïve downstream
  false-conflict risk for reference-frame, jurisdiction, and temporal scopes;
  see `BENCHMARK_REPORT.md`. This does not justify hiding context mismatches.
- External text (`Dimension.key/value`, `Definition.term/text/framework`) is
  length-bounded and validated but does not reject control/format characters the
  way core `Id` does (a hardening consistency gap).
- `ContextObject.timestamp` accepts naive datetimes while `_now()` produces
  aware UTC, so mixed-awareness is possible.

## Deferred Work

- Any per-axis claim-compatibility policy remains a downstream
  reasoning/novelty decision. The new false-conflict sentinel supplies evidence
  for that future contract without changing context relation semantics.
- Control-character rejection for external text; naive-timestamp rejection.

## Contract Changes

- None to downstream consumers (reasoning, novelty, validation are not yet
  implemented). The comparison baseline is a documented CEG decision recorded in
  `docs/adr/0008-context-comparison-baseline.md` per AGENTS.md ("Record material
  cross-module decisions in docs/adr/"). `docs/adr/0002-claim-context-separation.md`
  is consistent with the implementation.

## Security Notes

- All external text treated as untrusted: validated (non-empty str) and
  length-bounded; resource limits (max dimensions, label length, reason length,
  mismatched keys) guard denial-of-service.
- The derived comparison result Id uses a bounded sha256 digest over immutable
  inputs (no secrets), preventing id-length overflow and result-identity
  collision for long/adversarial ids.
- Dependency-boundary test enforces no forbidden imports; provenance is required
  on every record and result (missing provenance is a typed failure).

## Definition-of-Done Audit

Per `ceg/context/AGENTS.md` Definition of Done:

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | All domain objects exported via `__init__.py` `__all__`; `compare_contexts` returns `CompatibilityResult`; 64 tests pass |
| Tests and benchmark gates pass | PASS | 64 module tests plus checksum/schema/golden benchmark tests; 12/12 fixture conformance; runtime CI and resource cost published |
| Provenance/failures are visible | PASS | `ContextObject` requires `ProvenanceRef` (`MissingProvenanceError`); typed failures `MalformedInputError`/`ResourceLimitError`; `Uncertainty` on abstention; activity carries method/version/provenance/time |
| docs/ADR are current | PASS | ADRs 0002/0008 remain consistent; ADR 0017 records the shared benchmark and false-conflict contract |
| No forbidden dependency or cross-module redesign | PASS | `test_dependencies.py` import scan green; only core + ontology + stdlib imported; no downstream/economics/storage |
