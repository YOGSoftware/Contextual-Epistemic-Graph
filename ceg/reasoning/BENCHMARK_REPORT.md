# Reasoning Benchmark Report

## Result

The four bounded reasoning baselines produced every expected synthetic result.
This validates implementation conformance on the published fixture family; it
does not establish general logical completeness, calibrated real-world belief,
or scientific truth.

| Workload (500 cases) | Median | p95 | Median 95% bootstrap CI | Throughput/s | Peak traced bytes |
|---|---:|---:|---:|---:|---:|
| Baseline loop | 0.008 ms | 0.010 ms | 0.008–0.009 ms | 60,299,083.5 | 376 |
| Symbolic Horn | 18.669 ms | 18.777 ms | 18.407–18.744 ms | 26,783.0 | 240,299 |
| Binary Bayesian update | 11.265 ms | 11.463 ms | 11.061–11.426 ms | 44,386.6 | 6,511 |
| Grounded argumentation | 27.512 ms | 28.118 ms | 27.235–27.963 ms | 18,174.1 | 11,316 |
| Lossless coordination | 11.558 ms | 11.786 ms | 11.521–11.781 ms | 43,259.9 | 2,919 |

Expected-case accuracy was 1.0 for symbolic, probabilistic, argumentation, and
coordination fixtures.

## Method

- Harness: `benchmarks/benchmark_reasoning.py`
- Dataset/version: `ceg-reasoning-synthetic-v1`
- Dataset/license: deterministic generated fixtures; no external dataset or
  license
- Cases per repetition: 500
- Repetitions: 9
- Seed: 16001
- Confidence interval: percentile bootstrap of median, 2,000 resamples
- Clock: `time.perf_counter_ns`
- Resource metric: peak bytes reported by `tracemalloc`
- Environment: macOS 26.6.1 arm64, Python 3.14.6

Run from the repository root:

```text
PYTHONPATH=ceg/reasoning:ceg/reasoning/symbolic:\
ceg/reasoning/probabilistic:ceg/reasoning/argumentation:\
ceg/core:ceg/ontology:ceg/graph:ceg/context:ceg/evidence:\
ceg/models:ceg/provenance \
ceg/context/.venv/bin/python \
ceg/reasoning/benchmarks/benchmark_reasoning.py
```

## Coverage and limitations

The symbolic cases cover entailed, contradicted, both, and unknown outcomes.
The probabilistic case checks an analytically known binary posterior and the
unit suite separately checks dependent-evidence abstention and raw subgroup
calibration. The argument fixture checks grounded defense/rejection; the unit
suite covers mutual attack, self-attack, annotative support, empty frameworks,
and context ambiguity. Coordination checks lossless complete composition; unit
tests cover missing, duplicate, unrequested, and context-mismatched methods.

Social/demographic subgroup analysis is not applicable to these structural
synthetic fixtures. Future corpus benchmarks must publish domain/subgroup error
analysis, annotation provenance, licenses, calibration, and abstention rates.
