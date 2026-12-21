# Development Guide

## Source-checkout setup

Researchers and application developers can create an offline environment with:

~~~text
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python examples/01_quickstart.py
~~~

Use --dev to install the pinned pytest, mypy, and Ruff versions in
requirements-dev.txt. The bootstrap exposes the separately owned module source
directories; it does not replace module packaging or the authoritative verifier
below.

The repository contains bounded implementations for the modules listed below;
the remaining modules are specification-only. Record exact setup commands in
the chosen package manager and do not fabricate commands for unfinished work.

Work in one owned module. Read root/local `AGENTS.md`, Module Map, linked designs, dependency interfaces, and relevant ADRs. Use short branches, focused commits, typed public boundaries, and review for contract changes. Never mix formatting or unrelated redesign with a module change.

Tests progress from unit and property tests to cross-module contract, adversarial, benchmark, migration, and reproducibility tests. CI should run formatting, lint, type checking, unit/contract tests, citation-link checks, and benchmark smoke tests. Semantic benchmarks publish dataset/version/license, split method, baseline, metric, confidence interval, and failure analysis.

Production modules must not silently depend on notebooks or exploratory research code. Experiments live under `research/`, record hypothesis/method/data/seed/environment/results/limitations, and graduate only after reproducibility, license/security review, stable interface design, tests, benchmark evidence, documentation, and an ADR where architecture changes.

Cross-module contract changes begin with a conflict note and impact review. New research claims cite [References](REFERENCES.md). “Unknown” and rejected hypotheses are legitimate results.

## Implemented module verification

Run the current `core`, `ontology`, `provenance`, `context`, `evidence`,
`models`, `graph`, `storage`, `reasoning`, `retrieval`, `novelty`, `validation`,
`reputation`, `ai`, `api`, `security`, `economics`, and `governance` unit,
cross-module integration,
type, lint, and format gates from the repository root with:

```text
sh scripts/verify_core_ontology.sh
```

For a single bootstrapped development environment, use
`CEG_PYTHON="$PWD/.venv/bin/python" sh scripts/verify_core_ontology.sh`.
This is the CI path. Use an absolute interpreter path because the script
changes directories. It includes the community CLI, panel replay, KnowledgeFi
scenarios and classroom example.

By default the runner uses each module's existing local virtual environment (`models`,
`graph`, `storage`, `reasoning`, `retrieval`, `novelty`, `validation`,
`reputation`, `ai`, `api`, `security`, `economics`, and `governance` reuse the
compatible `context` environment), runs the eighteen-module integration contract plus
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
Retrieval-derived novelty priors must use ADR 0021's `select_priors` and
`assess_selected_novelty` contract; manual conversion that drops ranking,
coverage, source provenance, or reasoning envelopes is prohibited. Durable
applications register every nested type explicitly with the storage-owned
`ExplicitDomainJsonCodec` and retain the codec name/version while history uses
it.
Validation's conservative procedural workflow, conflict/disagreement cases,
calibration wiring, and limitations are documented in
`ceg/validation/BENCHMARK_REPORT.md`; procedural outcomes are never truth labels.
Reputation's domain-local procedural history and mandatory reliability
abstention without independently resolved outcomes are documented in
`ceg/reputation/BENCHMARK_REPORT.md`; procedural alignment is never predictive
accuracy.
AI's citation-gated proposal boundary, explicit abstention/blocking behavior,
and safety limitations are documented in `ceg/ai/BENCHMARK_REPORT.md`;
retrieval reachability is never citation entailment, and machine output always
requires an independent human workflow.
API's transport-neutral DTO, authenticated cursor, authorization, mutation, and
asynchronous-operation contracts are documented in `ceg/api/BENCHMARK_REPORT.md`;
the structural benchmark establishes boundary conformance, not semantic
accuracy or transport performance.
Security's cross-cutting exact-revision threat/control contract, explicit
abstention, least-privilege transitions, and replay defenses are documented in
`ceg/security/BENCHMARK_REPORT.md`; linked evidence never establishes control
effectiveness.
Economics' exact validated-contribution boundary and explicit no-transfer
control are documented in `ceg/economics/BENCHMARK_REPORT.md`; procedural
outcomes, confidence, consensus, credentials, reputation, and wealth never
establish truth, social value, or reward entitlement.
Governance's manual-ratification proposal, ballot, decision, policy, and appeal
route boundary is documented in `ceg/governance/BENCHMARK_REPORT.md`; no vote,
credential, reputation, or wealth input automatically establishes truth,
adoption, protocol mutation, or treasury execution.

## Researcher-workbench and documentation checks

The repository-wide verifier also runs tests/ux, type-checks and lints the
ceg.CEG facade/fixture loader, and checks all executable examples. For a focused
loop in a bootstrapped environment:

~~~text
.venv/bin/python -m pytest tests/ux
~~~

Do not merge a public snippet that is not represented by an executable example
or smoke test.
