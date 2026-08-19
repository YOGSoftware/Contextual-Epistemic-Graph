# Graph Benchmark and Golden-Fixture Follow-up

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0017.** Six checksum-pinned traversal/projection
golden cases, reproducible quality/performance/resource metrics, structural
subgroup analysis, and `BENCHMARK_REPORT.md` now satisfy the bounded baseline
requirement.

## Problem

Typed traversal and induced-subgraph behavior integrate correctly, but no
versioned graph fixture corpus or benchmark satisfies the module guide.

## Root cause

ADR 0013 chose a deterministic simple-path/induced-projection baseline while
ranking, canonical-form, workload scale, and performance tradeoffs remained
open.

## Required fix

Publish versioned/licensed graph fixtures covering cycles, disconnected nodes,
path explosion, exact entity/derivation revisions, and projections. Measure
correctness, resource-limit behavior, latency/memory, confidence intervals, and
representative structural subgroups before changing traversal/ranking policy.

## Affected modules/interfaces

`traverse`, `induce_subgraph`, graph fixture/benchmark tooling, and reasoning or
retrieval consumers. Current graph records and exact revision references should
remain stable.

## Tests required

Fixture loading/version checks, deterministic path/projection reproduction,
cycle and resource-bound adversarial cases, exact upstream revision retention,
benchmark reproducibility, and the full nine-module gate.

## Definition of done

The artifact satisfies `ceg/graph/AGENTS.md`, publishes limitations and
resource costs, and any semantic/performance-policy change is ADR-backed with
all module and integration gates passing.
