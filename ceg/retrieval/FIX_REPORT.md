# Retrieval Benchmark Follow-up

## Resolution status

**RESOLVED on 2026-08-20 through the ADR 0017 fixture contract.** The
checksum-pinned CC0 `ceg-retrieval-recall` v1.0.0 corpus, public-interface
evaluator, Recall@k/error metrics, typed resource-failure regression,
fixed-seed performance harness, subgroup analysis, and `BENCHMARK_REPORT.md`
are implemented. Measured morphology/paraphrase/candidate-cap limitations are
research findings, not unresolved benchmark-contract defects.

## Problem

The lexical retrieval baseline, public invariants, and graph/storage integration
pass, but `ceg/retrieval/AGENTS.md` requires benchmark evidence and no versioned
relevance corpus or Recall@k benchmark is implemented. The interrupted report
incorrectly marked this gate PASS while also describing it as future work.

## Root cause

ADR 0018 deliberately stabilized deterministic lexical recall before choosing
semantic, graph, citation, hybrid, threshold, or aggregation policies. The
implementation session ended during final review before the missing benchmark
was classified honestly.

## Affected interfaces and modules

`retrieval.retrieve`, `Query`, `Candidate`, `Ranking`, and external benchmark
tooling; upstream `graph` and `ontology` fixtures; future `novelty` and `ai`
consumers. No production interface change is currently required.

## Required fix

Publish a versioned and licensed query/relevance corpus with annotation
provenance. Measure Recall@k, empty-result abstention, lexical subgroup and
paraphrase failures, deterministic replay, latency/memory, confidence intervals,
and fixed seeds. Compare the lexical baseline before proposing another adapter
or aggregation rule through a new ADR.

## Tests required

- Schema, version, license, checksum, and annotation-provenance validation.
- Exact graph/node/entity/query revision and provenance preservation.
- Golden Recall@k and empty-result cases, including morphology/paraphrase,
  disconnected graph, candidate caps, and adversarial resource bounds.
- Subgroup/error analysis and reproducible benchmark smoke tests in the root
  gate.
- Full ten-module integration, type, lint, and format gates.

## Definition of done

The benchmark requirements in `ceg/retrieval/AGENTS.md` are satisfied with
published limitations; Recall@k and resource metrics reproduce from fixed
fixtures/seeds; no score is presented as truth; any semantic/API change is
ADR-backed; all repository gates pass.
