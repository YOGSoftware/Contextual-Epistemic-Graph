# Models Benchmark and Golden-Fixture Follow-up

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0017.** Five checksum-pinned golden cases,
reproducible quality/performance metrics, context/revision preservation tests,
and `BENCHMARK_REPORT.md` now verify declaration conformance separately from
scientific adequacy.

## Problem

The exact declared-approximation baseline is integrated and tested, but the
module has no versioned benchmark/golden-fixture artifact and therefore remains
PARTIAL against its guide.

## Root cause

ADR 0011 deliberately separates declaration lookup from empirical adequacy;
representative model-comparison data and an inference policy were deferred.

## Required fix

Publish versioned/licensed fixtures for exact declarations, revision mismatch,
validity domains, unrelated models, and abstention. Benchmark the existing
declarative contract separately from any future empirical adequacy classifier;
do not treat model status, probability, or consensus as truth.

## Affected modules/interfaces

`assess_approximation`, model/context fixture and benchmark boundaries, and
downstream reasoning. A new empirical classifier would require its own typed
contract and ADR rather than changing declaration semantics silently.

## Tests required

Loadable fixture/version checks, exact broader-model revision and full-context
preservation, abstention/error cases, reproducible metrics and confidence
intervals, and the full nine-module gate.

## Definition of done

The benchmark meets `ceg/models/AGENTS.md`, distinguishes declaration
conformance from scientific validity, publishes limitations, and leaves all
public contracts and integration tests green unless an ADR explicitly changes
them.
