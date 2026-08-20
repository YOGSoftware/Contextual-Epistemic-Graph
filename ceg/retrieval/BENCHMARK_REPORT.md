# Retrieval Recall Benchmark

## Result

The lexical `retrieve` baseline matched all **9/9** versioned fixture outcomes
and expected ranking payloads with zero graph/query/node/entity/index/provenance/
activity preservation failures. This is contract conformance, not retrieval
quality.

Across the seven queries with non-empty relevance judgments:

- mean Recall@k: **0.7381**;
- perfect-recall rate: **4/7 (57.1%)**;
- morphology case: **0.5 Recall@k**;
- semantic-paraphrase case: **0.0 Recall@k**;
- candidate-cap case: **0.6667 Recall@k**;
- false-negative empty-result rate: **1/7 (14.3%)**.

The separate no-relevant-document case returned an empty ranking as valid
abstention. The derived-index overflow case raised typed `ResourceLimitError`
and was not counted as abstention, preserving the software-failure/epistemic-
state boundary.

## Dataset and method

- Contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-retrieval-recall` version 1.0.0
- SHA-256: `c4ef61eae3ec0880d4c8f2d772981616ac605c09529286b05f95020cecb01e3b`
- License: CC0-1.0; curated structural fixtures, no external personal data
- Annotation provenance: EXAMPLES, ROADMAP, AI architecture, and ADR 0018
- Split: exhaustive curated benchmark set; no fitting or train/test split
- Coverage: exact/multi-term recall, morphology, semantic paraphrase,
  candidate truncation, valid empty result, disconnected graph, normalization,
  and typed resource exhaustion
- Performance: 500 cases x 9 repetitions; seed 17017; 2,000 bootstrap samples

Median time was **119.258 ms per 500 cases** (95% bootstrap interval
119.045-119.345 ms), throughput **4,192.6 cases/s**, and peak traced memory
**306,659 bytes** on macOS arm64/Python 3.14.6.

## Calibration and error analysis

Probability calibration is not applicable: candidate score is the fraction of
normalized query terms matched, not a probability, confidence value, or truth
verdict. Subgroup contract conformance is 1.0 because the fixture records the
baseline's intended and known outcomes; actual Recall@k above exposes its
quality limitations independently.

The morphology and semantic-paraphrase failures satisfy ADR 0018's revisit
condition for comparative retrieval research. They do not identify which
semantic, graph, citation, stemming, or hybrid adapter should be adopted.

## Limitations

The corpus is a small curated structural set, not a representative query
population and not an external relevance study. Runtime confidence intervals
describe local execution variability, not uncertainty in mean retrieval
quality. Candidate caps make Recall@k dependent on `k`; relevance judgments are
binary and do not assess graded relevance, precision, NDCG, freshness, access
control, or poisoned-index robustness.

Run from the repository root:

```text
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/retrieval \
  ceg/context/.venv/bin/python benchmarks/benchmark_completed_modules.py
```
