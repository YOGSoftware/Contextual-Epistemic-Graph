# Evidence Benchmark and Golden-Fixture Follow-up

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0017.** Eight checksum-pinned golden cases,
reproducible quality/performance metrics, subgroup and abstention reporting,
boundary-preservation tests, and `BENCHMARK_REPORT.md` now satisfy the bounded
baseline requirement.

## Problem

The deterministic bearing/dependence baseline is integrated and tested, but no
loadable `EXAMPLES.md` fixture contract or benchmark artifact satisfies the
module guide.

## Root cause

ADR 0010 intentionally mirrors declared bearing and explicit copy/source links;
representative annotated corpora and weighting policy were deferred rather than
guessed into the API.

## Required fix

Publish versioned/licensed fixtures for declared bearing, copied/shared-source
dependence, incomplete graphs, and abstention. Measure classification,
abstention, source-dependence error, resource cost, confidence intervals, and
subgroups before proposing aggregation or weighting.

## Affected modules/interfaces

`assess_evidence`, `assess_dependence`, fixture/benchmark tooling, and future
reasoning/validation consumers. Current public records need not change.

## Tests required

Fixture loading/version validation, exact revision/copy-link preservation,
independent/dependent/underspecified cases, reproducible metrics, and the full
nine-module integration gate.

## Definition of done

The artifact satisfies `ceg/evidence/AGENTS.md`, documents limitations and
annotation provenance, preserves typed failures/abstention, and supports any
semantic change with an ADR and passing integration tests.
