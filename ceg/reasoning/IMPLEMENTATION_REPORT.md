# reasoning Implementation Report

## Status

COMPLETE — bounded lossless coordination baseline.

## Implemented

`ReasoningRequest`, `MethodResult`, `ReasoningActivity`, and
`CompositeAssessment`; typed method selection; exact target/context alignment;
lossless wrapping; deterministic request-order composition; explicit partial
abstention; duplicate-method adversarial rejection.

## Files Changed

`reasoning/{object,domain,compose}.py`, public `__init__.py`, coordinator and
dependency tests, shared benchmark/report, ADR 0016, and this report.

## Public Interfaces

`MethodKind`, `ReasoningRequest`, `MethodResult`, `ReasoningActivity`,
`CompositeStatus`, `CompositeAssessment`, `record_method_result`, and `compose`.

## Important Decisions

Composition retains the symbolic, probabilistic, and argumentation payloads.
It reports only completeness and never synthesizes consensus, probability, or
truth. Context and exact claim revision must agree across every method result.

## Dependency Assumptions

Consumes sibling reasoning result contracts plus canonical core/context values.
Sibling methods consume graph, evidence, models, and provenance-bearing values.
No downstream, persistence, economics, or governance dependency exists.

## Tests Added

Complete/partial composition, request ordering, lossless envelopes, duplicate
and unrequested methods, context mismatch, provenance separation, dependency
scanning, and full upstream reasoning fixtures.

## Verification Commands

```text
cd ceg/reasoning
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../graph:../context:../evidence:../models:../provenance:symbolic:probabilistic:argumentation \
  ../context/.venv/bin/python -m mypy --cache-dir=/tmp/ceg-reasoning-mypy \
  reasoning symbolic/symbolic probabilistic/probabilistic argumentation/argumentation \
  tests symbolic/tests probabilistic/tests argumentation/tests
../context/.venv/bin/python -m ruff check --no-cache reasoning symbolic probabilistic argumentation tests conftest.py benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache reasoning symbolic probabilistic argumentation tests conftest.py benchmarks
```

## Verification Results

Reasoning suite: **41 passed**. Mypy and Ruff lint/format: **passed**.
Synthetic benchmark: 1.0 expected-case accuracy; coordination median 11.558 ms
per 500 cases (95% bootstrap CI 11.521–11.781 ms).
The repository twelve-module gate passes **837 tests**, including a twelve-test
integration suite and eleven shared benchmark-contract tests. The integration
contract composes all three reasoning methods over complete upstream records
and persists the lossless composite through storage.

## Known Limitations

No cross-method semantic aggregation, voting, threshold, or conflict
translation is defined. `PARTIAL` means a requested method is absent, not that
the target is false or invalid.

## Deferred Work

Additional method adapters and empirically justified decomposable comparison
belong to later benchmarked work. ADR 0021 now preserves complete reasoning
payloads through novelty's retrieval-derived prior-selection trace; validation
consumes the same immutable composite without collapsing method semantics.

## Contract Changes

New reasoning APIs only. No upstream shared interface or identity taxonomy
changed. ADR 0016 records the cross-module impact.

## Security Notes

Public constructors validate identity kinds, exact revisions, immutable tuples,
context alignment, bounded method sets/text, activity provenance separation,
and duplicate-method manipulation.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior through public contracts | PASS | coordinator APIs and tests |
| Tests and benchmark gates | PASS | 41 tests; synthetic v1 report |
| Provenance/failures visible | PASS | activities, typed errors, partial abstention |
| Docs/ADR current | PASS | ADR 0016 and benchmark report |
| Dependency/scope discipline | PASS | AST dependency tests; no upstream changes |
