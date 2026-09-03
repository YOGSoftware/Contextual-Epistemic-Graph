# api Implementation Report

## Status

COMPLETE

## Implemented

- Immutable external `ResourceDTO`, exact `ResourceRevision`, `ResourceLink`,
  method-scoped `EpistemicDTO`, and recursively immutable JSON value records.
- Explicit projection from application/domain records that preserves identity,
  resource version, provenance, timestamp, context, uncertainty, epistemic
  state, and exact linked revisions without inferring domain semantics.
- Deterministic JSON-compatible document projection that cannot mutate the DTO
  and rejects bare universal `truthScore` fields at any nesting level.
- Opaque HMAC-SHA256 cursor encoding with stable declared ordering, exact
  resource/provenance revision, supported-schema checks, size bounds, strict
  base64url parsing, and typed tamper failures.
- `MutationRequest` with mandatory idempotency key, create/update-specific
  absence or exact-version preconditions, optional context/provenance, stable
  request fingerprint, and injected authorization.
- Canonical principals, least-privilege authorization port/actions, and typed
  authorization denial.
- Versioned asynchronous `Operation` records with authorization, monotonic
  revisions, distinct activity provenance, deterministic transitions, explicit
  abstention, exact result revisions, and schema-coherent failure records.
- Stable `APIError` codes and retryability with leakage-safe mapping from core
  and API failures.
- A versioned CC0 seven-case structural benchmark and an ontology/context/API
  integration regression.

## Files Changed

- `ceg/api/api/`: public package, validation helpers, DTOs, authorization,
  mutations, authenticated cursors, errors, and asynchronous operations.
- `ceg/api/tests/`: 49 normal, invariant, edge, adversarial, dependency,
  benchmark, and review-regression tests.
- `ceg/api/benchmarks/` and `ceg/api/BENCHMARK_REPORT.md`: synthetic fixture,
  executable benchmark, measurements, error analysis, and limitations.
- `ceg/api/pyproject.toml`: package metadata, direct core dependency, and strict
  test/lint/type configuration.
- `docs/adr/0024-transport-neutral-api-boundary.md`: bounded v1 architecture and
  deferred adapter decisions.
- `tests/integration/test_api_boundary.py`: exact ontology-backed context
  projection and cursor round-trip regression.
- `scripts/verify_core_ontology.sh` and `docs/DEVELOPMENT.md`: fifteen-module
  verification wiring and documented command.

## Public Interfaces

- Resource records: `Field`, `JSONObject`, `ResourceRevision`, `ResourceLink`,
  `EpistemicDTO`, `ResourceDTO`, `DomainResource`, `project_resource`, and
  `resource_document`.
- Pagination: `Cursor`, `CursorCodec`, and `SortDirection`.
- Mutation: `MutationKind`, `Precondition`, `MutationRequest`,
  `mutation_fingerprint`, and `authorize_mutation`.
- Authorization: `Principal`, `APIAction`, `AuthorizationPort`, `authorize`, and
  `AuthorizationError`.
- Operations: `Operation`, `OperationStatus`, `start_operation`, and
  `transition_operation`.
- Errors: `APIError`, `APIErrorCode`, `ConflictError`, `RateLimitError`,
  `TemporaryDependencyError`, and `error_from_exception`.

## Important Decisions

- The package is transport-neutral. HTTP, OpenAPI, GraphQL, serialization
  negotiation, and application-service orchestration remain external adapters.
- Domain objects remain canonical. API DTO fields are supplied explicitly and
  projection never introspects a graph or invents epistemic meaning.
- Every reference crossing the boundary pins identity, version, and provenance;
  method-scoped epistemic representations also carry method version and may
  preserve context and uncertainty.
- Cursors are opaque authenticated state, not client-editable offsets. Key
  rotation and expiry remain adapter decisions.
- Mutation contracts specify idempotency/preconditions but do not implement an
  idempotency store or persistence transaction.
- Unknown is valid: asynchronous work can terminate as `ABSTAINED` with an
  explicit uncertainty explanation and no result/error.
- Structural benchmark conformance is not semantic accuracy or service
  performance.

## Dependency Assumptions

Production imports only the canonical `core` identifiers, versions,
provenance references, and typed failures. Application/domain records satisfy
the small structural `DomainResource` protocol. Authorization policies are
injected through `AuthorizationPort`.

The module imports no concrete storage, transport, ontology, context,
reasoning, validation, AI, economics, governance, benchmark, notebook, or
research implementation. The root integration test consumes public ontology
and context types only outside production code.

## Tests Added

- Exact resource/context/epistemic/link projection, immutable documents,
  unknown states, UTC validation, finite values, size/depth/order constraints,
  malformed domain adapters, and nested universal-truth-score rejection.
- Cursor deterministic round-trip, exact revision preservation, tamper/wrong-key
  rejection, malformed alphabet and signed non-UTF-8 payloads, schema
  compatibility, secret bounds, and constructor validation.
- Create/update preconditions, deterministic request binding, idempotency-key
  validation, canonical scopes, injected allow/deny decisions, and malformed
  authorization ports.
- Operation success/abstention/failure paths, terminal transitions, stale
  versions, reused provenance, authorization, malformed target, constructor
  coherence, and error-schema consistency.
- Stable safe error mapping, retryability, optional early-error provenance,
  dependency AST boundary, benchmark smoke, and cross-module context projection.

## Verification Commands

```text
cd ceg/api
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-api-mypy api tests benchmarks
../context/.venv/bin/python -m ruff check --no-cache api tests benchmarks
../context/.venv/bin/python -m ruff format --check --no-cache api tests benchmarks
PYTHONDONTWRITEBYTECODE=1 ../context/.venv/bin/python benchmarks/benchmark_api.py

cd ../..
sh scripts/verify_core_ontology.sh
git diff --check
```

## Verification Results

- API module: **49 passed**.
- API mypy: success, **18 source files** checked.
- API Ruff lint: passed.
- API Ruff format: **18 files already formatted**.
- Full API benchmark: **7/7** contract cases. Median 145.910 ms per
  3,500 checks over nine repetitions; 95% bootstrap interval
  144.405–147.004 ms; about 23,987.3 checks/s; 14,247 peak traced bytes.
- Root integration/fixture phase: **27 passed**.
- Full fifteen-module repository gate: **942 passed** (915 module tests plus
  27 root integration/benchmark tests); all configured module/root mypy, Ruff
  lint, Ruff format, and validation/reputation/AI/API benchmark smoke gates
  passed.
- `git diff --check`: passed.

## Known Limitations

- No HTTP/GraphQL server, OpenAPI document, authentication provider,
  application service, durable idempotency store, rate-limit backend, audit-log
  writer, or storage adapter is implemented here.
- Cursor key rotation, expiry, revocation, confidentiality, and distributed
  replay controls belong to deployment adapters; cursor payloads are
  authenticated but not encrypted.
- The synthetic benchmark is structural evidence only and does not estimate
  factuality, policy correctness, real transport performance, fairness, or
  security coverage.
- Resource-family-specific schemas and content negotiation remain open.
- Errors intentionally use stable generic messages; localized presentation and
  adapter-specific status codes are deferred.

## Deferred Work

- Add protocol adapters and generated schemas only after an application-service
  contract selects a transport and versioning policy.
- Compare cursor expiry/key-rotation and distributed idempotency approaches
  against real workloads and threat tests.
- Add bulk/event streams, deletion/redaction behavior, and public/private ID
  policies only through separately reviewed versioned contracts.
- Benchmark actual network/serialization/storage adapters in their owning
  layers; do not reinterpret the structural baseline as a service SLO.

## Contract Changes

No upstream production contract changed. ADR 0024 introduces the new
pre-release API public boundary. The repository verifier and Development Guide
now include `api`, and one root integration test consumes existing public
ontology/context interfaces without changing them.

## Security Notes

- External text rejects control/format characters and has explicit size/depth
  bounds; JSON numeric values must be finite.
- Cursor signatures use HMAC-SHA256 with constant-time comparison, strict
  base64url parsing, bounded token size, and an explicit supported-schema set.
- Authorization is injected and deny decisions are typed; malformed or
  non-boolean authorization implementations fail closed.
- Mutation replay inputs bind to a deterministic SHA-256 fingerprint and writes
  cannot omit an absence/exact-version precondition.
- Raw internal exception messages are never copied to external `APIError`
  records. Early failures may lack provenance, but trace IDs remain mandatory.
- Review regressions cover hidden nested `truthScore`, signed invalid UTF-8,
  malformed operation targets, and mismatched operation/error schemas.

## Definition-of-Done Audit

| Requirement | Status | Evidence |
|---|---|---|
| Confirm terms and fixtures | PASS | API/Security/Examples docs, ADR 0024, versioned CC0 fixture |
| Define ports/value types | PASS | `api/dto.py`, `api/auth.py`, public `__all__` |
| Implement minimal baseline | PASS | projection, cursor, mutation, operation, and error contracts |
| Preserve identity/context/uncertainty/provenance | PASS | DTO invariants plus root ontology/context projection regression |
| Typed failure and explicit abstention | PASS | `APIError` mapping, `OperationStatus.ABSTAINED`, adversarial tests |
| Invariants/adversarial tests | PASS | 49 module tests including four independent-review regressions |
| Benchmark | PASS | 7/7 full/smoke contract, version/license/seed/subgroups/runtime interval/resource metrics |
| Document limitations/stabilize | PASS | ADR 0024, Benchmark Report, this report |
| Allowed dependencies only | PASS | AST boundary test, mypy, production imports only `core` |
| Tests/type/lint/format | PASS | clean 942-test repository gate and all static gates |

All required Definition-of-Done items are PASS.
