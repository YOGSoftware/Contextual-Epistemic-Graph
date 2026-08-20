# Graph Operations Benchmark

## Result

Traversal and induced projection matched all **6/6** versioned golden cases
with zero graph/query/revision/path/projection/provenance preservation failures.
Acyclic, branching, cyclic, disconnected, and projection subgroups each scored
1.0; no case abstained.

## Dataset and method

- Shared contract: `ceg.benchmark.fixture.v1` (ADR 0017)
- Dataset: `ceg-graph-operations` version 1.0.0, CC0-1.0
- SHA-256: `57b53ee5279fb781316da2049a2f203ebff268e80d4ff20b3cb723c2ac037d5e`
- Coverage: linear and branching traversal, cycle-safe simple paths, isolated
  start, canonical induced projection, and empty projection
- Performance: 500 cases × 9, seed 17017, 2,000 bootstrap samples

Median time was **62.007 ms per 500 cases** (95% bootstrap interval
61.815–62.274 ms), throughput 8,063.6 cases/s, and peak traced memory 348,131
bytes.

## Limitations

The fixtures are small structural conformance cases, not representative
large-graph workload evidence. Path-explosion resource limits remain covered by
unit/adversarial tests rather than deliberately exhausting the benchmark
process. Runtime receives a bootstrap interval; no population-level semantic
claim is made. Use the command in the context benchmark report to reproduce all
five shared-contract results.
