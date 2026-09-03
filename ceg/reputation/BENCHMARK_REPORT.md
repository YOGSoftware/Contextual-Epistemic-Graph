# Reputation Procedural-History Benchmark

## Result

The v1 baseline passed **7/7** structural contract cases for unanimous
procedural outcomes, noisy disagreement, justified abstention, sparse history,
coordinated unanimity, and credential stress. It emitted **zero numeric
reliability estimates**, as required when only procedural outcomes are
available.

One coordinated-unanimity case remains explicitly undetected. This is a known
input limitation, not evidence that the panel or reviewed claim is reliable.

## Dataset and method

- Dataset: `ceg-reputation-procedural-history` version 1.0.0
- License: CC0-1.0; synthetic structural records, no personal data
- Annotation provenance: `docs/REPUTATION.md`, `docs/VALIDATION.md`, ADR 0020,
  and ADR 0022
- Split: exhaustive curated contract cases; no fitting or train/test split
- Subgroups: resolved-procedure, noisy, abstaining, sparse, coordinated, and
  credential-stress
- Baseline: exact validation event derivation, domain-local no-decay profile,
  and mandatory reliability abstention without independent resolution
- Metrics: event-signal contract conformance, score-emission count, subgroup
  conformance, known undetected coordination, runtime, throughput, and peak
  traced memory
- Seed: 22001

On Darwin 25.6.0 arm64 / Python 3.14.6, 500 iterations of seven checks over
nine repetitions took a median **2.946 ms per 3,500 checks** (95% bootstrap
interval **2.928–3.063 ms**), or approximately **1,187,883 checks/s**, with
**1,352 peak traced bytes**.

The interval measures local runtime variability only. The structural corpus is
not representative behavioral evidence.

## Calibration and error analysis

Calibration is **not applicable**: no case supplies an independently resolved
truth label, and the baseline emits no numeric reliability score. Reporting a
Brier score, calibration curve, or confidence interval over reviewer quality
would invent semantics not present in the data.

Unanimous support and rejection yield procedural-alignment events, not accuracy
events. Disagreement remains unresolved; abstention remains explicit. Sparse
history does not trigger a guessed score. Credential metadata is intentionally
absent from the decision rule. The coordinated panel looks procedurally aligned
because validation records alone do not reveal undisclosed coordination, so the
benchmark reports one undetected-coordination scenario.

The fixture does not model real scientific resolution, identity continuity,
Sybil linkage, reciprocal rating, selective participation, domain drift,
privacy leakage, appeals at population scale, or adaptive adversaries.

## Reproduction

From `ceg/reputation`:

```text
PYTHONDONTWRITEBYTECODE=1 \
../context/.venv/bin/python benchmarks/benchmark_reputation.py
```

Use `--smoke` for the bounded CI check.
