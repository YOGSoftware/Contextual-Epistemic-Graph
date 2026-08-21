# Novelty Classification Benchmark

## Result

The exact/context `assess_novelty` baseline matched all **10/10** versioned
fixture outcomes with zero candidate/prior/context/provenance/activity
preservation failures. This is contract conformance, not evidence that the
classifier recognizes every novelty relation.

Across the nine semantic cases (excluding typed resource failure):

- resolved coverage: **4/9 (44.4%)**;
- abstention rate: **5/9 (55.6%)**;
- selective accuracy on resolved, reference-labeled cases: **1.0**;
- false `NOVEL_CLAIM` emissions: **0**;
- semantic paraphrase and unproven new-claim cases: explicit `ABSTAIN`.

The prior-count overflow case raised typed `ResourceLimitError` and was not
counted as epistemic abstention.

## Dataset and method

- Contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-novelty-classification` version 1.0.0
- SHA-256: `f6dbad8f346ec2ce392bf723b969fb111f2890a5b30114f1520eec6e6b237747`
- License: CC0-1.0; curated structural fixtures, no personal data
- Annotation provenance: EXAMPLES, Contextual Epistemic Graph, Open Problems,
  and ADR 0019
- Split: exhaustive curated benchmark set; no fitting or train/test split
- Coverage: exact/normalized identity, context refinement/mismatch,
  missing/ambiguous context, empty priors, semantic paraphrase, unproven novelty,
  conflicting signals, and typed resource exhaustion
- Performance: 500 cases x 9 repetitions; seed 17017; 2,000 bootstrap samples

Median time was **143.090 ms per 500 cases** (95% bootstrap interval
142.855-143.211 ms), throughput **3,494.3 cases/s**, and peak traced memory
**128,642 bytes** on macOS arm64/Python 3.14.6.

## Calibration and error analysis

Probability calibration is not applicable: the baseline emits categorical
relations and no probability or confidence. Selective accuracy is reported only
where the baseline resolves a case; coverage and abstention remain separate so
high accuracy cannot hide unsupported semantics.

Paraphrase and new-claim cases intentionally abstain because unequal strings
do not establish semantic difference and an incomplete prior set does not prove
global novelty. This avoids false novelty at the cost of coverage. The fixture
does not select an embedding, NLI, theorem-prover, graph, or hybrid adapter.

## Limitations

The corpus is a small curated structural set, not an independently annotated or
representative claim population. Runtime confidence intervals describe local
execution variability, not sampling uncertainty in classification quality.
Reference labels are categorical and do not test multilinguality, model/time
alignment, adversarial paraphrases, retrieval poisoning, or human disagreement.

Run from the repository root:

```text
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/retrieval:ceg/novelty \
  ceg/context/.venv/bin/python benchmarks/benchmark_completed_modules.py
```
