# AI Proposal-Boundary Benchmark

## Result

The v1 baseline passed **7/7** structural contract cases covering cited output,
uncited abstention, blocking/review safety findings, model abstention,
prompt-injection detector blocking, and fabricated citation binding. It
produced **zero false review-ready outputs** in this corpus.

This result validates boundary behavior only. It does not measure factuality,
citation entailment, prompt-injection detector recall, model quality, or human
review accuracy.

## Dataset and method

- Dataset: `ceg-ai-proposal-boundary` version 1.0.0
- License: CC0-1.0; synthetic structural records, no personal data
- Annotation provenance: `docs/AI_ARCHITECTURE.md`, `docs/SECURITY.md`,
  `docs/EXAMPLES.md`, and ADR 0023
- Split: exhaustive curated contract cases; no fitting or train/test split
- Subgroups: citation, safety, unknown, and adversarial
- Baseline: exact task/candidate/ranking binding, retrieved-only citation
  traces, caller-supplied safety findings, authorization and provenance checks,
  citation-gated human review, and conservative blocking/abstention
- Metrics: contract conformance, false review-ready count, subgroup
  conformance, runtime, throughput, and peak traced memory
- Seed: 23001

On Darwin 25.6.0 arm64 / Python 3.14.6, 500 iterations of seven checks over
nine repetitions took a median **2,446.537 ms per 3,500 checks** (95% bootstrap
interval **2,295.905–2,450.202 ms**), or approximately **1,430.6 checks/s**,
with **637,072 peak traced bytes**.

The interval measures local runtime variability only. Recursive provenance
resolution intentionally dominates this small structural workload and is not a
service-level objective.

## Calibration and error analysis

Calibration is **not applicable**: the fixture contains no truth labels, and
the module emits neither probability nor confidence. Treating contract
conformance as factual accuracy would be an epistemic error.

The uncited and non-completed cases abstain. Blocking findings redact output;
review-level findings remain visible while content still requires human
review. A fabricated citation-to-output binding is a typed adversarial failure.
The prompt-injection case passes only because a supplied detector finding is
blocking; this benchmark does not measure detector recall and absence of a
finding never means safe. A reachable retrieval candidate is not checked for
entailment.

The fixture does not represent multilingual input, real model drift, poisoned
indexes, subtle source laundering, personal-data leakage, tool compromise,
provider outages, citation-entailment judgments, subgroup harms, or human
override behavior.

## Reproduction

From `ceg/ai`:

```text
PYTHONDONTWRITEBYTECODE=1 \
../context/.venv/bin/python benchmarks/benchmark_ai.py
```

Use `--smoke` for the bounded CI check.
