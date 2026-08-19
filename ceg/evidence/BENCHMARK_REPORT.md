# Evidence Assessment Benchmark

## Result

Evidence bearing and dependence matched all **8/8** versioned golden cases with
zero revision/source/provenance/activity preservation failures. Bearing,
independent, dependent, and abstention subgroups each scored 1.0; two cases
abstained, for a **25.0%** abstention rate.

## Dataset and method

- Shared contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-evidence-assessment` version 1.0.0, CC0-1.0
- SHA-256: `72fcfc9d98364ac91c552fe45d0a7c6dc894edc5a36def6d9aeb08477501c719`
- Annotation basis: EXAMPLES, ADR 0010, source-dependence research
  [DONG-ETAL-2009]
- Coverage: support/weaken/neutral/unknown, independent sources, shared source,
  exact copy edge, and incomplete copy graph
- Performance: 500 cases × 9, seed 17017, 2,000 bootstrap samples

Median time was **33.387 ms per 500 cases** (95% bootstrap interval
33.202–33.589 ms), throughput 14,975.7 cases/s, and peak traced memory 87,776
bytes.

## Limitations

The corpus verifies declared bearing and explicit dependence, not evidence
truth, source quality, or learned weighting. It is curated rather than sampled;
runtime has a bootstrap interval, while structural accuracy is reported as
exhaustive conformance. Use the command in the context benchmark report to
reproduce all four results.
