# Security Benchmark Report

## Status

PASS for the structural v1 contract. This benchmark does not measure empirical
attack detection or control effectiveness.

## Dataset

- name: `ceg-security-controls`
- version: `1.0.0`
- license: `CC0-1.0`
- fixture: `benchmarks/fixtures/security_controls_v1.json`
- provenance: seven synthetic cases derived from `docs/SECURITY.md` and ADR
  0025; the annotations are contract expectations, not truth labels
- seed: `25001`

The cases cover evidenced and declared controls, complete-inventory gaps,
incomplete-inventory abstention, exact revision matching, authorization denial,
and conflicting-replay rejection. Subgroups are control state, abstention,
versioning, authorization, and adversarial input.

## Baseline and metrics

The baseline is `assess_controls` plus authorization and append-only reference
contracts. The primary metric is structural contract pass rate. A two-sided
95% Wilson interval is reported over individual scenario checks. Resource
metrics are end-to-end per-iteration latency and Python traced peak memory.

On Python 3.14.6 / macOS arm64, 1,000 iterations (7,000 checks) produced:

- contract pass rate: `1.0000`
- 95% Wilson interval: `[0.9994515, 1.0000000]`
- median iteration latency: `1.122 ms`
- p95 iteration latency: `1.214 ms`
- traced peak memory: `48,767 bytes`
- every recorded subgroup: PASS

Run:

```text
cd ceg/security
python benchmarks/benchmark_security.py
python benchmarks/benchmark_security.py --smoke
```

## Failure and error analysis

No structural case failed. The version subgroup confirms that a control pinned
to an older threat revision cannot cover a later threat revision. The
abstention subgroup distinguishes an actual gap (complete inventory) from
unknown coverage (incomplete inventory). The adversarial subgroup rejects
different content replayed at the same revision. Authorization fails closed.

## Limitations

The corpus is synthetic and intentionally small. It has no real attacks,
subpopulation labels, detector calibration, severity calibration, distributed
authorization backend, or durable-store workload. A perfect result establishes
only conformance to the published structural contract. Evaluating detector
recall, false positives, operational latency, red-team coverage, or mitigation
effectiveness requires independently licensed empirical datasets and a new ADR.
