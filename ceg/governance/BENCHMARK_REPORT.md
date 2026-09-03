# Governance Benchmark Report

## Scope

This report measures the bounded v1 structured-reason classifier used by the
manual-ratification governance baseline. It is contract and performance
evidence, not evidence that any governance institution is legitimate, fair,
capture-resistant, or production-ready.

## Dataset

- Name: `ceg-governance-manual-ratification`
- Version: `1.0.0`
- License: CC0-1.0
- Seed: `27001`
- Cases: 9 synthetic structural scenarios
- Subgroups: participation, epistemic separation, ontology compatibility,
  treasury, appeal, conflict, reputation, and capture stress

The corpus covers an empty panel, procedural validation input, an ontology
change, a no-transfer treasury input, a validation dispute, disclosed conflict,
non-numeric reputation, coordinated unanimity, and wealth concentration.

## Baseline and metrics

The baseline is `manual-ratification-v1`. Every case must emit the exact ordered
structured reasons, retain mandatory manual ratification, and produce no
automatic execution. Reported metrics are contract pass count, deferral count,
automatic executions, subgroup conformance, known undetected capture cases,
runtime, throughput, and peak traced memory. Calibration is not applicable:
the method emits neither probabilities nor truth labels.

## Full fixed-seed run

Command:

```text
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_governance.py
```

Environment: macOS 26.6.2 arm64, Python 3.14.6.

- Contract cases: **9/9 passed**
- Deferred cases: **9/9**
- Automatic executions: **0**
- Known capture scenarios not detected: **2**
- Iterations per repetition: **500**
- Checks per repetition: **4,500**
- Repetitions: **9**
- Median: **79.631 ms** per 4,500 checks
- Seeded bootstrap 95% median interval: **78.981–81.510 ms**
- Throughput: **56,510.5 checks/s**
- Peak traced memory: **5,472 bytes**
- Every subgroup contract passed.

The confidence interval describes local runtime variability only. It is not a
population or policy-quality confidence interval.

## Error and limitation analysis

The coordinated-unanimity and wealth-concentration scenarios are deliberately
reported as undetected. V1 has no identity, Sybil, bribery, delegation-capture,
or concentration detector. Its safety property is narrower: those inputs still
cannot trigger adoption, factual truth, protocol mutation, or treasury
execution.

The corpus is synthetic and curated. It does not model voter behavior,
legitimacy, representativeness, minority protection, jurisdiction, emergency
authority, coercion, apathy, or real treasury outcomes. No mechanism comparison
or welfare evaluation has selected an automatic governance rule.

## Reproduction

Use `--smoke` for the repository gate. The full command above uses fixed cases,
seeded bootstrap resampling, and emits all raw summary fields as JSON.
