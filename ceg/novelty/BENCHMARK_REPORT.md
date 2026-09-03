# Novelty Classification Benchmark

## Result

The exact/context baseline and ADR 0021 selected-prior path matched all
**13/13** versioned
fixture outcomes with zero candidate/prior/context/provenance/activity
preservation failures. This is contract conformance, not evidence that the
classifier recognizes every novelty relation.

Across the twelve semantic cases (excluding typed resource failure):

- resolved coverage: **5/12 (41.7%)**;
- abstention rate: **7/12 (58.3%)**;
- selective accuracy on resolved, reference-labeled cases: **1.0**;
- false `NOVEL_CLAIM` emissions: **0**;
- semantic paraphrase and unproven new-claim cases: explicit `ABSTAIN`.

The prior-count overflow case raised typed `ResourceLimitError` and was not
counted as epistemic abstention.

## Dataset and method

- Contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-novelty-classification` version 1.1.0
- SHA-256: `fc1e0afa3c1280d6df20dca56de1ca13dc4a0607bf8c6a9d8085707acad5e46e`
- License: CC0-1.0; curated structural fixtures, no personal data
- Annotation provenance: EXAMPLES, Contextual Epistemic Graph, Open Problems,
  ADR 0019, and ADR 0021
- Split: exhaustive curated benchmark set; no fitting or train/test split
- Coverage: exact/normalized identity, context refinement/mismatch,
  missing/ambiguous context, empty priors, semantic paraphrase, unproven novelty,
  conflicting signals, complete/truncated/empty retrieval selections, and
  typed resource exhaustion
- Performance: 500 cases x 9 repetitions; seed 17017; 2,000 bootstrap samples

Median time was **156.196 ms per 500 cases** (95% bootstrap interval
153.716-163.059 ms), throughput **3,201.1 cases/s**, and peak traced memory
**125,548 bytes** on macOS arm64/Python 3.14.6.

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
The three combined cases verify selected-prior contract behavior and report
Recall@k (1.0 complete, 0.5 truncated, undefined empty); they are not a
representative retrieval-quality sample.

Run from the repository root:

```text
PYTHONPATH=.:ceg/core:ceg/ontology:ceg/provenance:ceg/context:ceg/evidence:ceg/models:ceg/graph:ceg/storage:ceg/reasoning:ceg/reasoning/symbolic:ceg/reasoning/probabilistic:ceg/reasoning/argumentation:ceg/retrieval:ceg/novelty \
  ceg/context/.venv/bin/python benchmarks/benchmark_completed_modules.py
```
