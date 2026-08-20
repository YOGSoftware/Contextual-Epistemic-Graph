# Context Comparison Benchmark

## Result

`compare_contexts` matched all **12/12** versioned golden cases with zero
identity/version/context/provenance/activity preservation failures. All seven
structural subgroups scored 1.0. Four cases abstained (`UNDERSPECIFIED`), an
abstention rate of **33.3%**.

The separate false-conflict sentinel flagged **3 of 7 (42.9%)** annotated
non-conflicting claim-pair cases: reference frame, jurisdiction, and time. This
does not mean the returned `CONTEXT_MISMATCH` relation is wrong. It quantifies
the known risk if downstream code incorrectly translates a context mismatch
into claim contradiction. Downstream must inspect scope rather than mark either
claim false.

## Dataset and method

- Contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-context-comparison` version 1.0.0
- SHA-256: `f4d8dec56d21b78e6cb1662e597944965bbe8e7fbc2654b689d9d3142819d405`
- License: CC0-1.0; curated structural fixtures, no external data
- Annotation provenance: EXAMPLES, E2E scenarios, ADRs 0008/0009
- Split: exhaustive benchmark set; no fitting or train/test split
- Metrics: exact relation accuracy, abstention, subgroup accuracy, boundary
  preservation, and naïve false-conflict risk
- Performance: 500 cases × 9 repetitions; seed 17017; 2,000 bootstrap samples

Median time was **39.716 ms per 500 cases** (95% bootstrap interval
39.045–40.432 ms), throughput 12,589.4 cases/s, and peak traced memory 88,156
bytes on the recorded macOS arm64/Python 3.14.6 environment.

## Failure and limitation analysis

There were no contract or preservation failures. Accuracy is exhaustive over a
small curated corpus, so no sampling confidence interval is claimed for
semantic validity; the confidence interval describes runtime variability.
These fixtures do not justify per-axis tolerance or universal claim
compatibility. They establish that distinct-scope cases remain visible and
that the false-conflict misuse is measurable.

Run from the repository root:

```text
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/retrieval \
  ceg/context/.venv/bin/python benchmarks/benchmark_completed_modules.py
```
