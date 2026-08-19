# argumentation Implementation Report

## Status

COMPLETE — bounded grounded-extension baseline.

## Implemented

Immutable `Argument`, exact-revision `Attack`/`Support`, `SemanticsProfile`,
`ArgumentationActivity`, `ArgumentEvaluation`, and `Extension`; deterministic
grounded Dung least-fixed-point evaluation with accepted/rejected/undecided
partitions.

## Files Changed

`argumentation/{object,domain,semantics}.py`, public `__init__.py`, tests,
shared benchmark/report, ADR 0016, and this report.

## Public Interfaces

`Argument`, `Attack`, `Support`, `ExtensionSemantics`, `SupportTreatment`,
`SemanticsProfile`, `ArgumentationActivity`, `ArgumentEvaluation`, `Extension`,
and `grounded_extension`.

## Important Decisions

Grounded semantics follows Dung's attack framework [DUNG-1995]. Supports are
preserved as `ANNOTATIVE` and deliberately do not change acceptability. Exact
context equality is required; mixed contexts raise ambiguity. Empty/no-target
frameworks retain context and explicit uncertainty.

## Dependency Assumptions

Premises preserve exact claim/evidence revisions. The module consumes core and
full contexts; it does not reinterpret evidence bearing or graph traversal.

## Tests Added

Unattacked acceptance, attack rejection, mutual/self attack, defense,
annotative support, empty-framework abstention, mixed-context ambiguity,
dangling relations, provenance separation, and extension state coherence.

## Verification Commands

See `ceg/reasoning/IMPLEMENTATION_REPORT.md`.

## Verification Results

Included in **41 passing reasoning tests**; mypy/Ruff passed. Benchmark:
1.0 expected-case accuracy, 27.512 ms median per 500 frameworks, 95% bootstrap
CI 27.235–27.963 ms.

## Known Limitations

Only grounded abstract argumentation is implemented. Supports have no bipolar
semantics; no preferred/stable extensions, argument weights, premise defeat,
priorities, dialogue protocol, or natural-language argument extraction exists.

## Deferred Work

Additional semantics require explicit profiles, comparison corpora, and
benchmark evidence. Validation remains downstream.

## Contract Changes

New argumentation package only; no shared interface changed.

## Security Notes

Framework sizes are bounded; exact endpoints must resolve; relation identities
are unique; contexts cannot be silently merged; public state partitions and
evaluations are cross-validated.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Public owned behavior | PASS | grounded contracts and evaluator |
| Invariants/failures/provenance | PASS | constructors and adversarial tests |
| Benchmark | PASS | synthetic defended-framework workload |
| Docs and dependencies | PASS | ADR 0016; dependency test |
