# validation Implementation Report

## Status

**COMPLETE** for the bounded conservative human-validation baseline.

## Implemented

- Immutable, versioned, provenance-bearing `Submission`, `Assignment`,
  `Review`, `Outcome`, `Appeal`, and `WorkflowActivity` records.
- Full submission preservation of the novelty candidate/assessment, candidate
  context and canonical vocabulary, evidence artifacts/source links, exact
  evidence assessments, source-dependence assessment, reasoning composites,
  and author agent revisions.
- Deterministic machine pre-screen flags for abstaining novelty, missing/unknown
  evidence, absent/under-specified/dependent source analysis, and absent/partial
  reasoning. Flags never decide truth or reject a submission.
- Conflict-aware assignment and explicit independence attestation. Excluded
  attempts remain auditable.
- Authorized independent review with exact assignment/submission/input
  revisions, rationale, canonical expertise scope, confidence, and abstention.
- Conservative aggregation with an explicit quorum: only unanimous panels
  produce procedural support/reject states; disagreement remains contested and
  insufficient/all-abstaining panels abstain. Every review, distribution, and
  dissent reference is retained.
- Evidence/procedure appeals and newer-version re-evaluation with a fresh panel,
  exact prior outcome/appeal links, and no mutation of history.
- Narrow authorization and provenance-resolution ports. Activity/input anchors
  and exact actor/reviewer/author agent revisions must resolve.
- Technology-neutral append/exact/latest/history repository port plus a
  bounded, non-canonical in-memory reference implementing idempotent replay,
  typed tampering, monotonic revision history, and stale-version failure.

## Files Changed

- `ceg/validation/validation/` — public domain records, workflow commands,
  ports, typed failures, validation helpers, and repository reference.
- `ceg/validation/tests/` — unit, cross-dependency, workflow, authorization,
  adversarial, provenance, versioning, and benchmark smoke tests.
- `ceg/validation/benchmarks/benchmark_validation.py` and
  `BENCHMARK_REPORT.md` — reproducible synthetic procedural benchmark.
- `ceg/validation/pyproject.toml` — package/test configuration.
- `docs/adr/0020-conservative-human-validation-workflow.md` — baseline decision
  and impact record.
- `docs/DEVELOPMENT.md` and `scripts/verify_core_ontology.sh` — completed-module
  verification integration; the verifier now suppresses bytecode writes.
- `tests/integration/test_completed_modules.py` — root novelty -> validation ->
  provenance -> storage boundary regression.

## Public Interfaces

- Records: `Submission`, `Assignment`, `Review`, `Outcome`, `Appeal`,
  `WorkflowActivity`, `RevisionRef`, `AggregationPolicy`, `ValidationObject`,
  `Uncertainty`.
- Enums: `ValidationAction`, `PreScreenFlag`, `PreScreenStatus`, `ConflictKind`,
  `AssignmentStatus`, `ReviewVerdict`, `OutcomeStatus`, `AppealGround`.
- Commands: `submit`, `assign`, `record_review`, `aggregate`, `file_appeal`,
  `reevaluate`.
- Ports: `AuthorizationPort`, `ProvenanceResolver`, `ValidationRepository`.
- Reference: `InMemoryValidationRepository`.
- Failures: `AuthorizationError`, `InvalidTransitionError`, plus canonical core
  malformed/missing-provenance/adversarial/stale/resource failures.

## Important Decisions

- Outcomes are procedural records, never claim-truth labels. Confidence,
  consensus, credentials, reputation, and wealth have no voting weight.
- Quorum is caller-selected and recorded; the module does not hide a policy
  default. The only v1 aggregation family is conservative unanimity.
- Machine pre-screening only flags incomplete/uncertain inputs for human review.
- Reviewer selection/randomization is an application/research policy. The
  module records caller assignments and enforces disclosed conflicts,
  independence attestation, unique panel identities, and fresh appeal panels.
- Existing core identity kinds suffice (`PROPOSAL`, `RESULT`, `REVIEW`,
  `DECISION`, `ACTIVITY`); no upstream taxonomy migration was required.
- A validation-local activity always has provenance distinct from every direct
  input. Agent records and nested context vocabulary anchors are resolved at
  the trust boundary.

## Dependency Assumptions

Production code imports the repository-wide `core` value foundation and the
four allowed upstream domain packages: novelty, evidence, provenance, and
reasoning. It imports no downstream consumer, storage adapter, API, AI,
economics, governance, reputation, benchmark, notebook, research, or simulation
module.

The upstream novelty assessment pins prior claim/context revisions but does not
embed every prior candidate/context record. Validation preserves that exact
trace without inventing a graph/retrieval resolver; richer prior-resolution is
the existing novelty boundary follow-up, not a validation redesign.

## Tests Added

- Submission preservation and deterministic pre-screen behavior.
- Raw evidence/source-link plus evidence-assessment/dependence coherence.
- Canonical context vocabulary and nested provenance resolution.
- Conflict/author exclusion, independence, actor authorization, exact agent
  resolution, and assignment/review immutability.
- Review confidence, expertise, rationale, input-subset, malformed-text,
  malformed-collection, and resource-bound checks.
- Unanimous support/reject, disagreement, no-majority regression, quorum,
  all-abstain, duplicate-reviewer, dissent, appeal, stale re-evaluation, and
  fresh-reviewer behavior.
- Repository exact/latest/history, replay, tampering, stale version, capacity,
  and malformed lookup behavior.
- AST dependency guard and reproducible benchmark smoke test.

## Verification Commands

```text
cd ceg/validation
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty:. \
../context/.venv/bin/python -m pytest -p no:cacheprovider

MYPYPATH=../core:../ontology:../provenance:../context:../evidence:../models:../graph:../reasoning:../reasoning/symbolic:../reasoning/probabilistic:../reasoning/argumentation:../retrieval:../novelty \
../context/.venv/bin/python -m mypy --cache-dir=/tmp/ceg-validation-mypy validation tests

../context/.venv/bin/python -m ruff check --no-cache validation tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache validation tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_validation.py

cd ../..
sh scripts/verify_core_ontology.sh
```

## Verification Results

- Validation unit/contract/adversarial suite: **32 passed**.
- Mypy: **Success: no issues found in 17 source files**.
- Ruff lint and format: **passed**.
- Full benchmark: **7/7** procedural checks; two abstaining scenarios; one
  explicitly reported undetected-collusion scenario; synthetic delayed-truth
  Brier score 0.2825; median 353.989 ms per 3,500 checks (95% bootstrap interval
  352.979–354.663 ms), 9,887.3 checks/s, 12,731 peak traced bytes.
- Full twelve-module repository gate: **837 passed** (813 module tests plus 24
  repository integration/benchmark tests); all module and repository mypy,
  lint, and format checks passed.

## Known Limitations

- The baseline cannot detect undisclosed collusion or Sybil coordination from
  review records alone; the benchmark exposes this rather than hiding it.
- Randomized/domain-aware reviewer selection, anonymity, adaptive quorum,
  aggregation alternatives, and high-stakes identity policy remain open.
- The synthetic corpus is structural and not representative evidence of real
  reviewer accuracy, behavior, or scientific validity.
- The Brier example validates metric wiring only and does not feed aggregation.
- No durable repository adapter is implemented here; storage owns adapters.
- Validation retains the complete ADR 0021 novelty prior trace and resolves all
  nested source/activity/context/reasoning provenance anchors before submit.

## Deferred Work

Run pre-registered, licensed honest/noisy/colluding behavioral experiments and
compare reviewer-selection, quorum, aggregation, anonymity, and appeal policies
before adding another method version. A storage-owned adapter may implement the
published repository port separately.

## Contract Changes

No upstream public interface changed. This mission introduces the validation
module contract and ADR 0020, and adds validation to the repository verifier.
Downstream reputation and economics remain untouched.

## Security Notes

Every transition is authorization-gated. Provenance anchors and exact agent
revisions resolve before transition creation. Activity provenance is distinct
from inputs. External text rejects control/format characters and is bounded;
panel/input cardinalities are bounded before expensive work. Conflicts,
abstentions, replay, tampering, stale versions, malformed adapters, and
unrecorded credentials have explicit results or typed failures. Review and
appeal history is immutable.

## Definition-of-Done Audit

- Owned behavior through public contracts: **PASS** — all six workflow commands
  and immutable owned records are public and exercised.
- Tests and benchmark gates: **PASS** — 32 module tests, 7/7 benchmark checks,
  a root validation boundary regression, and the 837-test repository gate.
- Provenance and failure visibility: **PASS** — resolvable anchors/agents,
  distinct activities, typed transition/auth/replay/stale/resource failures,
  abstention, and uncertainty tests.
- Documentation/ADR current: **PASS** — ADR 0020, benchmark report, development
  guide, verifier, and this report match the implementation.
- Dependency/scope constraints: **PASS** — AST guard and full import/type gates;
  no forbidden dependency or neighboring-module implementation.
- Security/adversarial cases: **PASS** — least privilege, conflict, fabricated
  identity, untrusted text, replay/tampering, stale version, duplicate reviewer,
  and resource-limit regressions.
