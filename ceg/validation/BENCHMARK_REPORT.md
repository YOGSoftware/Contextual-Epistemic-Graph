# Validation Workflow Benchmark

## Result

The conservative v1 workflow passed all **7/7** synthetic procedural checks:
unanimous support, unanimous rejection, noisy disagreement, all-reviewer
abstention, below-quorum abstention, conflict disclosure/exclusion, and the
documented behavior of an undisclosed colluding panel.

Two of five outcome scenarios abstained; the disagreement case remained
`CONTESTED`. This is expected selective procedural behavior, not a failure and
not an estimate of claim truth.

## Dataset and method

- Dataset: `ceg-validation-procedure` version 1.0.0
- License: CC0-1.0; synthetic structural fixtures, no personal data
- Annotation provenance: `docs/VALIDATION.md`, `docs/EXAMPLES.md`,
  `docs/SECURITY.md`, and ADR 0020
- Split: exhaustive curated structural cases; no fitting or train/test split
- Subgroups: honest-unanimous, noisy/disagreeing, abstaining, below-quorum, and
  disclosed-conflict panels
- Baseline: explicit quorum plus unanimous procedural aggregation; no majority,
  credential, confidence, reputation, or wealth weighting
- Seed: 17021
- Performance: 500 iterations of seven checks x 9 repetitions; 2,000 bootstrap
  samples for the median runtime interval

On Darwin 25.6.0 arm64 / Python 3.14.6, median time was **353.989 ms per
3,500 checks** (95% bootstrap interval **352.979–354.663 ms**), throughput
**9,887.3 checks/s**, and peak traced memory **12,731 bytes**.

## Calibration and error analysis

A four-observation synthetic delayed-truth confidence example produced Brier
score **0.2825**. It demonstrates metric wiring only. It is not a population
calibration estimate, a reviewer-quality threshold, or input to aggregation.
Abstaining reviews are excluded from that directional confidence example.

The corpus correctly keeps a 2-support/1-reject style noisy panel contested
instead of calling a majority true. Conflict disclosure records exclusion
rather than silently losing the attempted assignment. One undisclosed colluding
panel receives procedural support because the bounded baseline has no behavior
or relationship evidence from which to detect coordination; this is reported
as **one undetected-collusion scenario**, not hidden as contract success. The
fixture does not model sophisticated adaptive collusion, Sybil identities,
domain drift, privacy leakage, delayed source correction, or real behavioral
response to incentives. Adversarial/unrecorded credentials are covered as a
typed module regression rather than a behavioral benchmark case.

## Reproduction

From `ceg/validation`:

```text
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:. \
../context/.venv/bin/python benchmarks/benchmark_validation.py
```

Use `--smoke` for the bounded CI check. Runtime intervals describe local
execution variability only; the synthetic corpus is not representative
scientific-validity evidence.
