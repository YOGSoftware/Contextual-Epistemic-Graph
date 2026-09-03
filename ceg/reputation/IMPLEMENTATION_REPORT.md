# reputation Implementation Report

## Status

**COMPLETE** for the bounded procedural-history baseline in ADR 0022.

## Implemented

- Immutable, versioned, provenance-bearing `ReputationEvent`, `DomainProfile`,
  `ReliabilityEstimate`, and `ReputationActivity` records.
- Authorized `record_event`, `build_profile`, and `estimate_reliability`
  commands with exact agent revision and provenance-anchor resolution.
- Lossless event binding to an exact validation `Review` and `Outcome`,
  including reviewer identity, review/outcome revisions, procedural signal,
  appeal/re-evaluation state, and the reviewed candidate context.
- Exact domain scoping through a context-versioned canonical ontology term.
  Domain transfer, domain-version drift, subject drift, and event replay cannot
  be silently aggregated.
- Deterministic, no-decay domain profiles with complete ordered event history,
  derived counts, observation window, and explicit uncertainty.
- Conservative `ReliabilityEstimate` abstention. Validation v1 provides
  procedural outcomes rather than independently resolved truth, so the module
  emits neither a numeric score nor an interval and records why.
- Technology-neutral append/exact/latest/history repository port plus a bounded
  non-canonical in-memory reference with idempotent replay, conflicting-replay
  detection, cross-category identity protection, monotonic histories, stale
  failure, and capacity limits.
- A reproducible synthetic fixture/benchmark and a repository integration gate.

## Files Changed

- `ceg/reputation/reputation/` — public records, workflows, ports, repository
  reference, uncertainty, validation helpers, and failures.
- `ceg/reputation/tests/` — workflow, boundary, adversarial, repository,
  dependency, and benchmark tests.
- `ceg/reputation/benchmarks/`, `BENCHMARK_REPORT.md`, and `pyproject.toml` —
  fixture, runner, measured report, and package/test configuration.
- `docs/adr/0022-conservative-procedural-reputation-history.md` — semantic
  decision and revisit conditions.
- `docs/DEVELOPMENT.md`, `scripts/verify_core_ontology.sh`, and
  `tests/integration/test_completed_modules.py` — completed-module verification
  and validation-to-reputation boundary regression.

## Public Interfaces

- Records: `ReputationEvent`, `DomainProfile`, `ReliabilityEstimate`,
  `ReputationActivity`, `ReputationObject`, `Uncertainty`.
- Enums: `ReputationAction`, `EvidenceBasis`, `EventSignal`, `AppealState`,
  `DecayPolicy`, `EstimateStatus`, `EstimateReason`.
- Commands: `record_event`, `build_profile`, `estimate_reliability`.
- Ports: `AuthorizationPort`, `ProvenanceResolver`, `ReputationRepository`.
- Reference: `InMemoryReputationRepository`.
- Failure: `AuthorizationError`, plus canonical core malformed, ambiguity,
  missing-provenance, unsupported-semantics, adversarial, stale-version, and
  resource-limit failures.

## Important Decisions

- Procedural agreement is not predictive accuracy. ADR 0020's v1 accepted
  outcomes are unanimous, so converting agreement into a reliability score
  would be circular and non-discriminating. V1 records the history and
  abstains from numeric reliability.
- Confidence and credentials remain preserved inside the exact review but have
  no weight. Wealth, authority, economics, and downstream policy are absent.
- Reputation is domain-local. The domain ID and version must match both review
  expertise and a versioned definition term in the reviewed candidate context.
- Ontology-class domain binding is a typed unsupported semantic in v1 because
  the current context contract version-pins definition terms, not class
  records.
- Reputation records use prefix-separated `RESULT` IDs; the storage-owned
  `EVENT` identity kind is not reused.
- No time decay, transfer, sample threshold, calibration method, or aggregation
  policy is guessed.

## Dependency Assumptions

Production code imports only `core`, `provenance`, and `validation` plus the
standard library. Validation records are immutable and retain the candidate
context and full review panel. Provenance supplies stable anchors and exact
agent revisions. No downstream, economics, API, research, simulation, or
concrete storage import exists.

The available validation contract does not provide independently resolved
truth. That blocks numeric predictive-reliability estimation, but not the
bounded event/profile contract; the abstention is the public result rather
than an invented score.

## Tests Added

- Exact review/outcome, reviewer, context vocabulary, domain version,
  provenance, uncertainty, appeal state, and activity preservation.
- Procedural alignment, disagreement, justified abstention, empty history, and
  score abstention.
- Domain/subject/version isolation, confidence non-weighting, fabricated agent,
  unresolved provenance, authorization denial, wrong activity, unsupported
  class binding, replay double-counting, and collection bounds.
- Repository exact/latest/history, equal replay, conflicting replay,
  cross-category identity reuse, stale versions, malformed lookup, and
  capacity behavior.
- AST dependency guard, benchmark smoke gate, and root validation-to-reputation
  integration with storage envelope preservation.
- `docs/EXAMPLES.md` contains no reputation-specific fixture; the module uses
  general synthetic cases from `docs/REPUTATION.md` instead.

## Verification Commands

```text
cd ceg/reputation
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:../validation ../context/.venv/bin/python -m mypy --cache-dir=/tmp/ceg-reputation-mypy reputation tests
../context/.venv/bin/python -m ruff check --no-cache reputation tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache reputation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_reputation.py

cd ../..
sh scripts/verify_core_ontology.sh
```

## Verification Results

- Reputation unit/contract/adversarial suite: **19 passed**.
- Mypy: **Success: no issues found in 16 source files**.
- Ruff lint and format: **passed**.
- Full benchmark: **7/7** structural cases, zero numeric estimates, one
  explicitly reported undetected-coordination scenario; median 2.946 ms per
  3,500 checks (95% bootstrap interval 2.928–3.063 ms), approximately
  1,187,883 checks/s, 1,352 peak traced bytes.
- Full thirteen-module repository gate: **856 passed** (832 module tests plus
  24 repository integration/benchmark tests); all module and repository mypy,
  lint, format, and benchmark-smoke gates passed.

## Known Limitations

- No numeric predictive-reliability score is possible from the current
  procedural-only dependency contract. This is an explicit abstention, not a
  hidden default.
- Undisclosed collusion, Sybils, reciprocal review, selective participation,
  and identity transfer cannot be inferred from these records alone.
- V1 does not implement decay, cross-domain transfer, correction behavior,
  source-dependence scoring, assignment thresholds, or appeal-finality policy.
- The synthetic fixture establishes structural conformance, not real reviewer
  behavior or scientific validity. Calibration is not applicable without
  truth labels and numeric estimates.
- Exact reviews include rationale and may contain sensitive information.
  Event representations suppress nested review/outcome content to reduce
  accidental logging, but storage/API read authorization and redaction remain
  application responsibilities.
- The in-memory repository is non-durable; storage owns durable adapters and
  explicit domain codecs.

## Deferred Work

Define an ADR-backed, independently resolved, contextual outcome contract and
obtain licensed representative data before introducing a numeric method,
calibration, decay, thresholds, or aggregation. Any such method must use a new
version and retain the v1 histories and abstentions.

## Contract Changes

No upstream public interface changed. Reputation adds a downstream consumer of
validation, provenance, and core. Shared changes only register the completed
module in the development verifier and add one integration regression. No
economics, governance, validation-assignment policy, or storage adapter was
implemented.

## Security Notes

All transitions are least-privilege authorization-gated. Activity and input
provenance anchors must resolve; actors and subjects must match exact recorded
agent revisions; activity provenance cannot reuse input provenance. External
method and uncertainty text is bounded and rejects control characters. Event
collections and repository capacity are bounded. Exact membership, domain
binding, replay, tampering, identity-category reuse, stale histories,
fabricated identity, and missing lineage have typed failures. Nested review
rationale is excluded from record representations to reduce accidental log
leakage.

## Definition-of-Done Audit

- Owned behavior through public contracts: **PASS** — all three owned records,
  activity record, three commands, ports, and reference repository are public
  and exercised by `tests/test_workflow.py` and `tests/test_repository.py`.
- Tests and benchmark gates: **PASS** — 19 module tests, 7/7 benchmark cases,
  root integration coverage, and the 856-test repository gate.
- Provenance and failure visibility: **PASS** — exact anchors/agents,
  uncertainty/abstention, authorization, malformed, ambiguity, unsupported,
  adversarial, stale, missing-provenance, and resource failures are tested.
- Documentation/ADR current: **PASS** — ADR 0022, benchmark report, development
  guide, and this report match the code and measured run.
- Dependency/scope constraints: **PASS** — AST guard and full import/type gate;
  no forbidden dependency, circular import, persistence technology, downstream
  policy, or neighboring implementation.
- Security/adversarial behavior: **PASS** — least privilege, manipulation,
  replay, stale history, provenance fabrication, accidental rationale repr
  leakage, and denial-of-service bounds have regressions.
