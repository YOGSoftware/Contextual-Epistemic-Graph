# ai Implementation Report

## Status

COMPLETE

## Implemented

- Immutable, strict-UTC, provenance-bearing `ModelRun`, `CitationTrace`,
  `SafetyFinding`, and `AIProposal` records with local uncertainty.
- Exact binding of model runs to a retrieval ranking, proposed claim/context,
  and novelty or validation task revision.
- Citation traces that mean retrieved reachability only and bind an exact
  retrieval candidate plus output digest.
- Explicit safety source/category/severity records whose absence never
  certifies safety.
- Authorized `build_proposal` behavior with recursive nested provenance
  resolution:
  - cited completed output becomes `PENDING_HUMAN_REVIEW`;
  - uncited or non-completed output becomes `ABSTAINED` and is withheld;
  - a blocking finding becomes `BLOCKED` and content is withheld.
- Prompt/output hashing, bounded/control-free review content, collection
  limits, replay/tamper checks, deterministic proposal identity, and
  leakage-safe representations.
- `AIRepository` port and bounded append-only `InMemoryAIRepository` with
  exact/latest/history, idempotent replay, tamper, stale-version, category, and
  capacity semantics.
- A versioned CC0 seven-case structural benchmark and a root
  retrieval/novelty/AI/provenance/storage integration regression.

## Files Changed

- `ceg/ai/ai/`: public package, records, workflow, ports, uncertainty, errors,
  and reference repository.
- `ceg/ai/tests/`: 34 unit, boundary, adversarial, repository, dependency, and
  benchmark tests.
- `ceg/ai/benchmarks/` and `ceg/ai/BENCHMARK_REPORT.md`: fixture, executable
  benchmark, metrics, limitations, and reproduction instructions.
- `ceg/ai/pyproject.toml`: package metadata, direct dependencies, and test path.
- `docs/adr/0023-auditable-ai-proposal-boundary.md`: stabilized pre-release
  boundary and security decisions.
- `tests/integration/test_ai_boundary.py`: cross-module preservation test.
- `scripts/verify_core_ontology.sh` and `docs/DEVELOPMENT.md`: fourteen-module
  gate wiring and documented command.

## Public Interfaces

- Records: `AIObject`, `ModelRun`, `CitationTrace`, `SafetyFinding`,
  `AIProposal`, `Uncertainty`.
- Enums: `AIAction`, `RunStatus`, `CitationRelation`, `SafetyCategory`,
  `SafetySeverity`, `SafetySource`, `ProposalStatus`.
- Commands: `build_proposal`, `content_digest`.
- Ports/types: `AuthorizationPort`, `ProvenanceResolver`, `AIRepository`,
  `AIRecord`, `TaskInput`.
- Reference: `InMemoryAIRepository`.
- Failure: `AuthorizationError` plus canonical core typed failures.

## Important Decisions

- `AIObject.version` is the record/schema version; every record also carries an
  explicit method and `method_version` where a method applies.
- A full `novelty.Candidate` is required beside the task because an empty-prior
  `NoveltyAssessment` does not embed the proposed context. Exact pairing is
  validated rather than reconstructing scope from IDs.
- `ModelRun` stores prompt/output digests, not raw provider logs. Only bounded,
  control-free content that reaches the human-review state is retained on
  `AIProposal`; abstaining and blocked content is withheld.
- Retrieval membership is not citation entailment. The v1 citation relation is
  deliberately named `RETRIEVED_CANDIDATE`.
- Safety scanners and model providers are outside the domain module. Findings
  are explicit inputs; absence of findings is never interpreted as proof of
  safety.
- No probability, confidence, validation, truth, economic, or reward field is
  produced.

## Dependency Assumptions

Production imports only shared `core` and the declared `retrieval`, `novelty`,
and `validation` task interfaces. It imports no provenance implementation,
storage adapter, API DTO, security backend, economics, governance, benchmark,
research, notebook, or simulation package.

The injected resolver exposes the existing `latest_anchor(Id)` shape without
making `provenance` a production dependency. The injected authorization port
operates on canonical agent/task IDs.

## Tests Added

- Normal cited, uncited, blocking, review-level, model-abstaining, novelty,
  validation submission, and validation outcome behavior.
- Complete candidate context, task, ranking, model/tool, citation, uncertainty,
  and provenance preservation.
- Citation/output tampering, fabricated candidates, duplicate/replayed checks,
  unauthorized use, missing nested/result provenance, unsupported task modules,
  stale repository revisions, category identity reuse, and capacity limits.
- Untrusted text/control/resource bounds, UTC requirements, immutable records,
  prompt/output leakage-safe representations, and rejection of manually forged
  status, withheld content, or review content that no longer matches the
  recorded output digest.
- Apparent-contradiction language remains a proposal under the exact context;
  fabricated citation binding is a typed adversarial failure.
- AST dependency boundary, benchmark smoke, and root storage integration.

## Verification Commands

```text
cd ceg/ai
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=<declared dependency roots> ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-ai-mypy ai tests
../context/.venv/bin/python -m ruff check --no-cache ai tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache ai tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_ai.py

cd ../..
sh scripts/verify_core_ontology.sh
git diff --check
```

## Verification Results

- AI module: **34 passed**.
- AI mypy: success, **17 source files** checked.
- AI Ruff lint: passed.
- AI Ruff format: **18 files already formatted**.
- Full AI benchmark: **7/7** contract cases, **0** false review-ready outputs.
  Median 2,446.537 ms per 3,500 checks over nine repetitions; 95% bootstrap
  interval 2,295.905–2,450.202 ms; about 1,430.6 checks/s; 637,072 peak traced
  bytes.
- Root integration/fixture phase: **26 passed**.
- Full fourteen-module repository gate: **892 passed** (866 module tests plus
  26 root integration/benchmark tests); all module/root mypy, Ruff lint, Ruff
  format, and validation/reputation/AI benchmark smoke gates passed.
- `git diff --check`: passed.

## Known Limitations

- No model provider, prompt builder, safety scanner, citation-entailment model,
  human-review UI, API DTO, or durable storage adapter is implemented.
- The corpus is synthetic structural conformance evidence, not a population
  estimate of factuality, safety, fairness, detector recall, or human outcomes.
- Citation traces establish retrieval membership/reachability only.
- Prompt injection is blocked only when an injected detector supplies a
  blocking finding; detector coverage is outside v1.
- Recursive provenance resolution is intentionally conservative and measured
  as a local structural workload, not a service SLO.
- `TaskInput` is explicitly limited to novelty assessments and validation
  submissions/outcomes until another task contract is reviewed.

## Deferred Work

- Compare model/provider adapters only after versioned task-quality and safety
  corpora exist.
- Add citation-entailment and source-independence methods only with labeled
  evidence and calibration/error analysis.
- Add concrete durable codecs/adapters in `storage` and API/human workflows in
  their owning modules.
- Benchmark multilingual input, provider drift/outages, poisoned retrieval,
  privacy leakage, compromised tools, subgroup harms, and human override.

## Contract Changes

No upstream production contract changed. ADR 0023 introduces the new
pre-release AI public boundary. The repository verifier and Development Guide
now include `ai`, and one root integration test consumes public interfaces only.

## Security Notes

- External text is bounded and rejects Unicode control/format characters before
  reviewable persistence.
- Prompt and provider-output logs are represented by SHA-256 digests in
  `ModelRun`; pending proposal content and safety summaries are hidden from
  `repr`.
- Authorization is checked before proposal construction.
- Every nested provenance reference is resolved with a bounded traversal.
- Citation/safety identities, source membership, output binding, duplicates,
  and replay are checked before a proposal can become review-ready.
- Blocking/uncited output is withheld; absence of safety findings is not a
  safety certification.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Confirm terms and fixtures | PASS | AI/Security/Examples docs, ADR 0023, versioned CC0 fixture |
| Define ports/value types | PASS | `ai/domain.py`, `ai/ports.py`, public `__all__` |
| Implement minimal baseline | PASS | `build_proposal` citation gate and three conservative statuses |
| Invariants/adversarial tests | PASS | 34 module tests including provenance, authorization, tamper, replay, resource, leakage, and abstention |
| Benchmark | PASS | 7/7 full/smoke contract, version/license/seed/subgroups/error/runtime interval/resource metrics |
| Document limitations/stabilize | PASS | ADR 0023, Benchmark Report, this report |
| Allowed dependencies only | PASS | AST dependency test, mypy, no forbidden imports |
| Cross-module behavior | PASS | root retrieval/novelty/AI/provenance/storage regression |
| Tests/type/lint/format | PASS | clean 892-test repository gate and all static gates |

All required Definition-of-Done items are PASS.
