# Development Guide

The repository contains bounded implementations for the modules listed below;
the remaining modules are specification-only. Record exact setup commands in
the chosen package manager and do not fabricate commands for unfinished work.

Work in one owned module. Read root/local `AGENTS.md`, Module Map, linked designs, dependency interfaces, and relevant ADRs. Use short branches, focused commits, typed public boundaries, and review for contract changes. Never mix formatting or unrelated redesign with a module change.

Tests progress from unit and property tests to cross-module contract, adversarial, benchmark, migration, and reproducibility tests. CI should run formatting, lint, type checking, unit/contract tests, citation-link checks, and benchmark smoke tests. Semantic benchmarks publish dataset/version/license, split method, baseline, metric, confidence interval, and failure analysis.

Production modules must not silently depend on notebooks or exploratory research code. Experiments live under `research/`, record hypothesis/method/data/seed/environment/results/limitations, and graduate only after reproducibility, license/security review, stable interface design, tests, benchmark evidence, documentation, and an ADR where architecture changes.

Cross-module contract changes begin with a conflict note and impact review. New research claims cite [References](REFERENCES.md). “Unknown” and rejected hypotheses are legitimate results.

## Implemented module verification

Run the current `core`, `ontology`, `provenance`, `context`, `evidence`,
`models`, `graph`, `storage`, `reasoning`, `retrieval`, and `novelty` unit,
cross-module integration,
type, lint, and format gates from the repository root with:

```text
sh scripts/verify_core_ontology.sh
```

The runner uses each module's existing local virtual environment (`models`,
`graph`, `storage`, `reasoning`, `retrieval`, and `novelty` reuse the compatible
`context` environment), runs the eleven-module integration contract plus
checksum/schema/golden benchmark
smoke tests, and writes mypy caches under `/tmp`; it does not install
dependencies, execute the full repeated benchmark, or invoke unfinished
modules. The full shared fixture benchmark command and recorded environment are
documented in `ceg/context/BENCHMARK_REPORT.md`.
Retrieval's versioned Recall@k corpus and measured limitations are documented in
`ceg/retrieval/BENCHMARK_REPORT.md`; contract conformance must be reported
separately from retrieval recall quality.
Novelty's abstaining exact/context baseline, selective accuracy, coverage, and
semantic limitations are documented in `ceg/novelty/BENCHMARK_REPORT.md`;
epistemic abstention is reported separately from typed software failure.
