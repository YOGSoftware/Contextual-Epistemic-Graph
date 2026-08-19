# Models Approximation Benchmark

## Result

`assess_approximation` matched all **5/5** versioned golden cases with zero
revision/context/provenance/activity preservation failures. Declared,
abstention, unrelated, and version-mismatch subgroups each scored 1.0; two cases
abstained, for a **40.0%** abstention rate.

## Dataset and method

- Shared contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-models-approximation` version 1.0.0, CC0-1.0
- SHA-256: `47f780750ea98b92b34aa36198d9a78aa8fffe913084efdd0380a7ab97825300`
- Split: curated exhaustive structural cases; no model fitting
- Coverage: exact declaration with/without validity context, no declaration,
  broader-version mismatch, and unrelated model identity
- Performance: 500 cases × 9, seed 17017, 2,000 bootstrap samples

Median time was **30.610 ms per 500 cases** (95% bootstrap interval
30.216–30.783 ms), throughput 16,334.3 cases/s, and peak traced memory 85,466
bytes.

## Limitations

This measures declaration conformance, not empirical scientific adequacy. The
curated corpus is not a population sample, so the runtime median—not semantic
accuracy—receives a bootstrap confidence interval. No probability, model
status, or consensus is treated as truth. Use the command in the context
benchmark report to reproduce all four shared-contract results.
