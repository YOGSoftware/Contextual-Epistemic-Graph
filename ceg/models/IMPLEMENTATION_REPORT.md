# models Implementation Report

## Status

**PARTIAL.** The current implementation milestone is complete: public records,
the declared-approximation baseline, the model-store port/reference contract,
tests, typing, lint, format, ADR, and upstream integration verification are in
place. The module is not declared fully complete because the benchmark gate in
`ceg/models/AGENTS.md` is NOT IMPLEMENTED.

## Implemented

- `ModelObject`: immutable envelope requiring canonical identity, `Version`,
  `ProvenanceRef`, timestamp, and optional explicit `Uncertainty`.
- `Assumption`: first-class `ASSUMPTION` record with premise text and optional
  versioned, provenance-bearing ontology `Term`.
- `Prediction`: bounded proposition with optional claim target, complete
  versioned `Context`, and optional finite probability in `[0, 1]`. Probability
  is stored as belief under a model, never as truth.
- `ValidityDomain`: bounded applicability statement with an optional complete
  `Context` record.
- `Model`: `MODEL` record containing assumptions, parameters, predictions,
  validity, exact approximation declarations, lifecycle status, and label.
- `Theory`: specialized `Model` with explicit explanatory principles.
- `Approximation`: declaration targeting an exact broader-model `(Id, Version)`
  with optional validity domain; self-approximation is rejected.
- `ApproximationActivity` / `ApproximationResult` /
  `assess_approximation`: deterministic, auditable classification of declared
  relationships as `APPROXIMATES`, `UNRELATED`, or `UNDERSPECIFIED`.
- `ModelStore`: append/version-oriented port for assumptions, models, and
  theories, including exact-version and latest-version queries.
- `InMemoryModelStore`: non-canonical reference implementation for executable
  contract tests; it retains revisions and rejects stale appends, conflicting
  replay, and record-category changes.

## Files Changed

- `ceg/models/models/__init__.py`: public exports.
- `ceg/models/models/object.py`: common audit envelope.
- `ceg/models/models/uncertainty.py`: explicit uncertainty value.
- `ceg/models/models/assumption.py`: first-class assumption record.
- `ceg/models/models/prediction.py`: context-preserving prediction value.
- `ceg/models/models/validity_domain.py`: context-preserving validity value.
- `ceg/models/models/model.py`: model/status/approximation records and
  invariants.
- `ceg/models/models/theory.py`: theory specialization.
- `ceg/models/models/approximation.py`: declarative assessment activity/result.
- `ceg/models/models/ports.py`: version-aware storage port.
- `ceg/models/models/reference.py`: non-canonical append-only reference store.
- `ceg/models/tests/`: unit, invariant, failure/adversarial, store-contract,
  dependency, and cross-module integration tests.
- `docs/adr/0011-models-record-and-approximation-baseline.md`: public baseline
  and cross-module value-preservation decision.

## Public Interfaces

Exported from `models`:

- Records/values: `ModelObject`, `Uncertainty`, `Assumption`, `Prediction`,
  `ValidityDomain`, `Approximation`, `Model`, `Theory`.
- Enums: `ModelStatus`, `ApproximationRelation`.
- Assessment: `ApproximationActivity`, `ApproximationResult`,
  `assess_approximation(narrow, broad, activity)`.
- Persistence boundary: `ModelStore`, `InMemoryModelStore`.

`Model`, `Theory`, `Assumption`, activities, and results carry identity,
version, provenance, timestamp, and optional uncertainty. Prediction and
validity-domain components preserve a complete `Context`; assumptions preserve
a complete ontology `Term`.

## Important Decisions

- **Full upstream values, not lossy IDs:** scoped predictions and validity
  domains embed immutable `Context` records. Context identity, version,
  provenance, dimensions, definitions, and ontology vocabulary remain
  inspectable downstream.
- **Canonical assumption identity:** assumptions use core's `ASSUMPTION` kind
  and are versioned/provenance-bearing rather than anonymous text components.
- **Version-pinned approximation:** declarations target the exact broader model
  revision. A declaration for another revision abstains; it is not silently
  projected onto the current revision.
- **Declarative baseline only:** assessment mirrors declarations and never
  infers empirical adequacy. No declaration is `UNDERSPECIFIED`; a declaration
  with no validity domain remains visible but carries explicit uncertainty.
- **Truth separation:** probability, lifecycle status, declaration, and
  uncertainty are data, never truth verdicts.
- **Append/version semantics:** exact replay is idempotent; a newer version
  preserves history; stale or conflicting input is a typed failure. The
  in-memory implementation is a reference contract, not production storage.

## Dependency Assumptions

- Runtime imports are limited to direct upstream `core`, `ontology`, `context`,
  and the standard library. `tests/test_dependencies.py` enforces this boundary.
- `core` supplies canonical IDs, versions, provenance references, and typed
  failures. `ontology.Term` binds assumption vocabulary. `context.Context`
  carries applicability and ontology-backed dimensions.
- The module does not import provenance storage to resolve a `ProvenanceRef`;
  resolvability is enforced when records enter the lineage/storage boundary.
- No downstream reasoning, validation, economics, API, research, notebook, or
  simulation dependency exists, and no circular import was introduced.

## Tests Added

- `test_records.py`: construction, canonical IDs, provenance, vocabulary and
  context preservation, probability bounds, component shapes, limits,
  immutability, self-reference, status, and theory principles.
- `test_approximation.py`: declared/generalized scale approximation,
  `UNRELATED`, abstention, missing-domain uncertainty, version mismatch,
  deterministic/bounded result identity, activity provenance separation,
  malformed arguments, and canonical activity/result IDs.
- `test_reference.py`: port conformance, history/latest lookup, theory subset,
  unknown lookup, idempotent replay, conflict/tamper rejection, stale versions,
  record-category stability, and malformed queries.
- `test_integration.py`: `core -> ontology -> context -> models` preservation of
  canonical identity, versions, vocabulary, contexts, and provenance through an
  approximation result.
- `test_dependencies.py`: allowed-upstream import scan.

## Verification Commands

Run from `ceg/models` (the existing `context` environment was reused because
`models` does not yet have a local `.venv`):

```text
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../context ../context/.venv/bin/python -m mypy --cache-dir=/tmp/ceg-models-mypy models/ tests/
../context/.venv/bin/python -m ruff check --no-cache models/ tests/
../context/.venv/bin/python -m ruff format --check --no-cache models/ tests/
```

Run from the repository root:

```text
sh scripts/verify_core_ontology.sh
git diff --check
```

## Verification Results

- Models pytest: **48 passed**.
- Models mypy: **Success; no issues found in 17 source files** (one informational
  note that untyped test-function bodies are not checked by default).
- Models Ruff lint: **All checks passed**.
- Models Ruff format check: **17 files already formatted**.
- Repository verification runner: **PASS** — core 68 tests, ontology 74,
  provenance 48, context 64, evidence 75, models 48, and completed-module
  eight-module integration 5; all associated type/lint/format gates passed
  (**544 tests total**).
- `git diff --check`: **PASS**, no whitespace errors.

## Known Limitations

- **Benchmark gate NOT IMPLEMENTED:** no dataset/version/license, baseline,
  metrics, confidence intervals, calibration, resource-cost, subgroup/error
  analysis, or reproducible-seed report exists. The current algorithm is a
  deterministic declaration mirror, not a learned approximation classifier.
- `docs/EXAMPLES.md` is a declarative table rather than a loadable golden
  fixture. Its scale/approximation semantics are covered by generalized inline
  tests, not a fixture-loader contract.
- Text fields are non-empty and length/cardinality bounded but do not yet reject
  Unicode control/format characters consistently with core IDs.
- Caller-supplied timestamps may be naive even though generated defaults are
  aware UTC.
- A `ProvenanceRef` is structurally validated here but cannot be resolved
  without importing the forbidden/non-upstream provenance or storage module.

## Deferred Work

- Milestone 5 benchmark protocol and evidence: dataset/version/license,
  baseline, metrics/confidence intervals, calibration where meaningful,
  resource cost, subgroup/error analysis, and seeds.
- Any empirical or predictive inference that decides whether one model is an
  adequate approximation. That belongs in benchmarked downstream reasoning or
  validation, not this declarative baseline.
- Production persistence/normalization adapter in `storage`.
- Consistent control-character and timezone-awareness hardening if adopted as a
  cross-module policy.

## Contract Changes

- New pre-release `models` public contract recorded in ADR 0011.
- Callers must provide first-class identified `Assumption` records, full
  `Context` records for contextual prediction/validity, and a
  `broader_version` for every `Approximation` declaration.
- No existing upstream interface was modified. No neighboring module was
  implemented or redesigned.

## Security Notes

- External text and collection sizes are validated and bounded; derived result
  IDs use SHA-256 over immutable identity/version inputs to avoid ID-length
  amplification.
- Wrong ID categories, wrong types, missing provenance, non-finite/out-of-range
  probabilities, stale versions, conflicting replays, and record-category
  changes produce typed failures.
- Assessment activities must have provenance distinct from the assessed model
  records. Unknown or version-incompatible declarations abstain explicitly.
- Records are frozen dataclasses; the reference store never mutates or deletes
  an appended revision.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | `models/__init__.py`; 48 module tests exercise every exported owned type and assessment/store operation |
| Tests and benchmark gates pass | PARTIAL | Tests/type/lint/format and 544 completed-module/integration tests pass; benchmark gate is NOT IMPLEMENTED |
| Provenance and failures are visible | PASS | `ModelObject`, distinct `ApproximationActivity`, `ApproximationResult`, explicit `Uncertainty`, typed core errors; failure/abstention tests pass |
| Docs/ADR are current | PASS | ADR 0011 records value preservation, version-pinned declaration, abstention, and store semantics |
| No forbidden dependency or cross-module redesign | PASS | Dependency scan permits only core/ontology/context/stdlib; upstream interfaces unchanged; repository runner passes |

Overall Definition of Done: **PARTIAL** solely because the required benchmark
gate is not implemented. The module's implementation milestones make benchmark
work a distinct later stage; this report does not present the unbenchmarked
declarative baseline as empirical inference.
