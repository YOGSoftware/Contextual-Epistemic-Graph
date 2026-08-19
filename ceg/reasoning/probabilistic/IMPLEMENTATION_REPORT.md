# probabilistic Implementation Report

## Status

COMPLETE — bounded binary-update and raw-calibration baseline.

## Implemented

`Distribution`, `BeliefModel`, exact-revision `EvidenceLikelihood`,
`ProbabilityActivity`, dependence-aware `UpdateResult`, resolved `Forecast`,
validated subgroup `CalibrationSlice`, and `CalibrationReport`; binary Bayes
update and raw Brier/calibration summaries.

## Files Changed

`probabilistic/{object,domain,update,calibration}.py`, public `__init__.py`,
tests, shared benchmark/report, ADR 0016, and this report.

## Public Interfaces

The domain types above plus `update_belief` and `calibration_report`.

## Important Decisions

Likelihoods are supplied model assumptions, never inferred from evidence
direction. Updating requires an `INDEPENDENT` assessment covering the exact
evidence revisions. Dependence, incomplete/empty evidence, and impossible
observations abstain. Calibration publishes raw metrics without a quality or
truthfulness label [KOLLER-FRIEDMAN-2009; GNEITING-RAFTERY-2007].

## Dependency Assumptions

Consumes complete `Context`, `Model`, and `Evidence` records and the evidence
module's `DependenceAssessment`; imports no validation/reputation/economics.

## Tests Added

Analytic posterior, dependent abstention, duplicate evidence attack, exact
dependence coverage, zero-probability abstention, normalization/finite checks,
raw overall/subgroup calibration, empty calibration, provenance separation,
likelihood-bound identity, and public slice validation.

## Verification Commands

See `ceg/reasoning/IMPLEMENTATION_REPORT.md`.

## Verification Results

Included in **41 passing reasoning tests**; mypy/Ruff passed. Benchmark:
1.0 analytic expected-case accuracy, 11.265 ms median per 500 updates, 95%
bootstrap CI 11.061–11.426 ms.

## Known Limitations

Binary static beliefs only; no joint distribution, causal interpretation,
continuous variable, parameter learning, dependence correction, missing-data
model, or forecast-resolution policy. Calibration uses resolved cases supplied
by the caller and therefore does not correct selection bias.

## Deferred Work

Joint/dependence-aware models, calibration bins with representative corpora,
drift, and causal adapters require separately benchmarked contracts.

## Contract Changes

New probabilistic package only; no shared interface changed.

## Security Notes

Probabilities must be finite/normalized; inputs are bounded; exact duplicate
evidence is adversarial; dependence mismatch and provenance reuse fail visibly.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Public owned behavior | PASS | update/calibration APIs |
| Invariants/failures/provenance | PASS | constructors and tests |
| Benchmark/calibration | PASS | analytic workload and raw subgroup metrics |
| Docs and dependencies | PASS | ADR 0016; dependency test |
