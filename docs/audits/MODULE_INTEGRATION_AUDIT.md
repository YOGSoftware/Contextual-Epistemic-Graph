# CEG Completed-Module Integration Audit

Date: 2026-09-03

## Overall status

**PASS.** All eighteen completed modules satisfy their bounded public contracts
and pass the repository's unit, integration, type, lint, format, and configured
benchmark-smoke gates. All eighteen are **READY**.

This audit reverified all earlier repairs, added the completed governance module
to the matrix, and corrected dependency/consumer documentation that lagged the
implemented contracts. It found no runtime defect or architectural issue
requiring a module `FIX_REPORT.md`.

## Modules audited

| Module | Status | Readiness | Verified basis |
|---|---|---|---|
| `core` | PASS | READY | Canonical IDs, versions, provenance references, epistemic-state variants, relations, and typed failures; no upstream imports; 68 tests |
| `ontology` | PASS | READY | Canonical vocabulary, identified/versioned validation subjects, exact optional contexts, separate activities, structured violations, and explicit UNKNOWN; 76 tests |
| `provenance` | PASS | READY | Resolvable anchors, immutable revision histories, exact/latest/history queries, stale/tamper policy, exact agent revisions, and version-pinned derivations; 57 tests |
| `context` | PASS | READY | Ontology-backed dimensions/definitions and conservative comparison preserve complete context and vocabulary revisions; 64 tests |
| `evidence` | PASS | READY | Observation/evidence revisions, source/copy links, bearing, dependence, uncertainty, and provenance remain distinct; 77 tests |
| `models` | PASS | READY | Assumptions, theories, predictions, complete contexts, validity domains, exact approximation targets, and immutable histories are preserved; 48 tests |
| `graph` | PASS | READY | Typed nodes/edges, exact entity/derivation revisions, bounded traversal, and reproducible induced projections; 112 tests |
| `storage` | PASS | READY | Immutable records/events/blobs, exact snapshots, transactions/rollback, authorization, migration provenance, integrity, and codec compatibility; 61 tests |
| `reasoning` | PASS | READY | Symbolic, probabilistic, and argumentation semantics remain distinct; composition preserves targets, contexts, provenance, payloads, and partial abstention; 41 tests |
| `retrieval` | PASS | READY | Lexical recall preserves graph/node/entity/query/index revisions, graph/node provenance, uncertainty, truncation, and activity provenance; 95 tests |
| `novelty` | PASS | READY | Exact/context classification and ADR 0021 selection preserve retrieval/reasoning traces, revisions, coverage, uncertainty, and separate activities; 82 tests |
| `validation` | PASS | READY | Authorized submission/review/aggregation/appeal workflows preserve complete inputs, exact actors, dissent, uncertainty, nested lineage, and immutable histories; 32 tests |
| `reputation` | PASS | READY | Domain- and revision-local procedural histories preserve exact reviews/outcomes and explicitly abstain without independent truth labels; 19 tests |
| `ai` | PASS | READY | Citation-gated proposals preserve exact tasks, contexts, rankings, model/tool versions, safety findings, uncertainty, and mandatory review/abstention/blocking; 34 tests |
| `api` | PASS | READY | External DTOs, exact revision links, authenticated cursors, preconditioned mutations, authorization, safe errors, and deterministic operations preserve boundary semantics; 49 tests |
| `security` | PASS | READY | Exact generic revision references, separate activities, conservative control findings, authorized incidents/risk acceptance, immutable histories, and context/storage/API preservation; 30 tests |
| `economics` | PASS | READY | Exact validated contribution attribution, authorized no-transfer mechanisms, structured reward abstention, deterministic bounded simulation, immutable histories, and validation/reputation/provenance preservation; 25 tests |
| `governance` | PASS | READY | Exact policy/proposal/ballot/decision/appeal records, authorized actors, conflict exclusion, immutable histories, structured deferral, and validation/reputation/economics/provenance preservation; 23 tests |

## Contract and dependency audit

The production dependency graph is acyclic. Fresh-process imports passed in
both forward and reverse order for all twenty-one public packages, including the
three reasoning subpackages. Every declared `__all__` name exists and no
package repeats a public export; all 383 declared exports resolve.

- `core` imports no domain module.
- `ontology` and `provenance` import only `core`.
- `context` imports `core` and `ontology`.
- `evidence` imports only `core`, an allowed subset of its declared upstream
  contracts.
- `models` imports `core`, `ontology`, and `context`.
- `graph` imports `core` and `ontology`.
- `storage` imports only `core` and stdlib. Domain codecs require explicit
  application registration and perform no data-directed imports.
- Reasoning subpackages consume the documented graph/context/evidence/models
  contracts; the coordinator consumes their typed result packages plus
  `core`/`context`.
- `retrieval` imports `core` and `graph`; graph records retain ontology terms.
- `novelty` imports `core`, `context`, `retrieval`, and `reasoning`.
- `validation` imports only `core`, `novelty`, `evidence`, `provenance`,
  and `reasoning`.
- `reputation` imports only `core`, `provenance`, and `validation`.
- `ai` imports only `core`, `retrieval`, `novelty`, and `validation`.
- `api` production imports only `core`; domain/application values cross its
  structural projection protocol rather than becoming API-owned types.
- `security` production imports only `core`; exact generic revision references
  constrain feature records without importing those modules.
- `economics` imports `core`, `provenance`, `validation`, and `reputation`; no
  upstream package imports economics.
- `governance` imports `core`, `provenance`, `validation`, `reputation`, and
  `economics`; no upstream package imports governance and protocol operations
  remain downstream.

Module dependency tests and the independent AST/import review found no
downstream, economics, governance, storage-adapter, API-DTO, benchmark,
research, notebook, or simulation imports in epistemic production packages.

The map and local guides now name direct foundational inputs and the newly
implemented governance consumers consistently. Security remains a core-only
package and constrains governance without importing it.

## Public interfaces and domain-type consistency

Canonical cross-module `Id`, `IdKind`, `Version`, `ProvenanceRef`, relation,
epistemic-state, and failure types come from `core`; vocabulary comes from
`ontology`; complete contexts come from `context`. No parallel canonical ID,
version, provenance, context, evidence, or model implementation was found.

Module-local `Uncertainty`, activity/result envelopes, graph/retrieval queries,
provenance revision references, validation/security `RevisionRef`, storage
`Principal`, and API `Principal` are intentionally scoped values with different
owners and semantics. Persistence records and API DTOs remain adapters rather
than canonical domain objects.

Implementation reports were treated as historical evidence only. Several
reports retain repository totals from their implementation round; current
counts and statuses in this audit come from the checked source and fresh gate.

## Boundary preservation verified

- **Identity and revision:** ontology validation, lineage histories, context
  comparison, evidence assessment, model approximation, graph traversal,
  storage snapshots, reasoning composition, retrieval rankings, novelty prior
  selection, validation transitions, reputation profiles, AI proposals, API
  links/cursors, asynchronous operations, and security threat/control/workflow
  records pin required exact revisions. Economics contributions and optional
  reputation inputs retain their exact upstream objects and versions;
  governance retains exact policies, targets, publishers, proposers, voters,
  deciders, appellants, outcomes, estimates, and economics inputs.
- **Context and vocabulary:** contexts embed canonical ontology properties and
  optional terms; models/reasoning preserve complete contexts; novelty retains
  context comparison and selection traces; validation retains the candidate's
  ontology-backed context; reputation binds the reviewed domain term/version;
  AI retains the complete novelty candidate; API projection carries an exact
  `ResourceRevision` and never guesses scope. Economics embeds the complete
  validation outcome, so the ontology-backed candidate context remains
  reachable without an economics-owned duplicate. Governance embeds those
  upstream records rather than replacing their context with a vote or policy
  label.
- **Provenance:** records require `ProvenanceRef`; semantic activities remain
  distinct from input provenance; lineage exposes exact revision histories;
  validation/reputation/AI resolve nested anchors and exact agents at injected
  trust boundaries; economics and governance resolve activity/input anchors and
  exact actors;
  API resources, links, cursors, errors, and operation revisions retain
  explicit provenance where their lifecycle permits it.
- **Errors and epistemic states:** malformed, ambiguous, missing-provenance,
  stale, adversarial, authorization, unsupported-semantics/codec, conflict,
  resource-limit, and transient failures remain typed. Unknown, partial,
  truncated, underspecified, contested, abstaining, and blocked states are not
  silently converted to false, true, validated, safe, successful, or payable.
- **Semantic separation:** evidence bearing, dependence, model declarations,
  graph reachability, entailment, probability, argument status, retrieval
  match, novelty, validation procedure, reputation history, AI proposal state,
  API representation, economics reward abstention, and governance preferences
  are never collapsed into a universal truth, value score, or executable policy.
- **Persistence and external projection:** SQLite preserves exact revisions and
  snapshots across restart. Explicit durable codecs cover the complete ADR
  0021 selection trace and reputation estimate. AI proposal envelopes cross
  storage, then project through API with exact identity/version/provenance,
  context, method, uncertainty, task, and ranking links still visible. A
  security finding separately crosses context, storage, and API with the exact
  threat/context revisions and result provenance intact. The economics
  integration path crosses validation, reputation, provenance, economics,
  governance, and the generic in-memory storage boundary while retaining the
  complete upstream objects and emitting no amount, transfer, automatic
  adoption, or protocol mutation. Exact validation appeals route back to the
  validation procedure without rewriting either outcome or governance decision.

## Integration problems and fixes

### Fixed in this audit

1. **Dependency/consumer documentation lagged implementation.** Aligned the
   reasoning, novelty, validation, AI, and API guides with their direct use of
   canonical core foundations; added governance to the validation and
   provenance consumer lists; expanded the Module Map dependency cells; and
   made the security-to-governance constraint explicit.
2. **Development-guide wrapping drift.** Kept the eighteen-module runner
   description readable without changing its command or behavior.

No semantic algorithm or cross-module architecture changed.

### Previously applied and reverified

1. **Module Map API arrow/documentation drift.** Corrected the diagram and API
   dependency cell to represent `core` as upstream of `api`.
2. **Missing direct AI-to-API regression.** Extended
   `tests/integration/test_ai_boundary.py` so the existing retrieval → novelty
   → AI proposal scenario also crosses storage and API. The regression verifies
   exact proposal identity/version/provenance, ontology-backed context,
   method/version, uncertainty, pending-human-review state, and version-pinned
   task/ranking links. It deliberately does not expose AI content as validated
   truth.
3. **Security malformed-adapter boundary.** Actor/action/subject and
   exact-reference collections are validated before injected authorization or
   resolution adapters are invoked.
4. **Security/development dependency documentation drift.** Security's local
   guide and the repository runner documentation match ADR 0025 and the module
   map.
5. **Economics trust-boundary defects.** Economics authorization now inherits
   canonical `CoreError`; seeds are bounded to `[0, 2^63-1]`; regressions cover
   both behaviors.

### Bounded limitations, not module failures

- Retrieval is a measured lexical baseline with known morphology, paraphrase,
  and candidate-cap misses; its scores are recall signals, not truth.
- Novelty intentionally abstains on unequal proposition text or incomplete
  recall and does not emit unsupported `NOVEL_CLAIM` results.
- Validation cannot detect every undisclosed collusion/Sybil pattern; its
  benchmark reports the undetected case.
- Reputation has no independent resolved-outcome contract and therefore
  correctly emits no numeric predictive reliability.
- AI implements no provider, detector, or citation-entailment classifier;
  retrieval reachability is not evidential support and content requires review.
- API is transport-neutral and implements no server, authentication provider,
  durable idempotency store, rate-limit backend, or key-rotation policy.
- Security is a structural inventory baseline, not an empirical detector or
  calibrated risk model; documented evidence does not prove control
  effectiveness and external authorization/reference resolvers remain
  application adapters.
- Economics is an explicit no-transfer control: it does not estimate truth,
  social value, welfare, fairness, incentive compatibility, or a reward amount;
  its benchmark deliberately reports coordinated and Sybil cases it cannot
  detect.
- Governance is an explicit manual-ratification deferral baseline: it cannot
  adopt/reject proposals, mutate protocols or ontologies, transfer treasury
  assets, or detect undisclosed capture, coercion, collusion, or Sybils.
- Older domain envelopes do not uniformly reject control/format text or naive
  timestamps. Stricter downstream boundaries fail explicitly rather than
  silently normalizing them; a uniform migration requires an ADR.
- `core.ProvenanceRef` identifies a stable anchor rather than an exact anchor
  revision. Exact lineage records remain queryable separately.

No issue met the threshold for a new module `FIX_REPORT.md`.

## Tests and checks executed

Commands:

```text
sh scripts/verify_core_ontology.sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<all completed module roots> \
  ceg/context/.venv/bin/python -c '<forward/reverse import and __all__ checks>'
git diff --check
```

Fresh full-gate results:

- core: **68 passed**; mypy and Ruff lint/format passed;
- ontology: **76 passed**; mypy and Ruff lint/format passed;
- provenance: **57 passed**; mypy and Ruff lint/format passed;
- context: **64 passed**; mypy and Ruff lint/format passed;
- evidence: **77 passed**; mypy and Ruff lint/format passed;
- models: **48 passed**; mypy and Ruff lint/format passed;
- graph: **112 passed**; mypy and Ruff lint/format passed;
- storage: **61 passed**; mypy and Ruff lint/format passed;
- reasoning: **41 passed**; mypy and Ruff lint/format passed;
- retrieval: **95 passed**; mypy and Ruff lint/format passed;
- novelty: **82 passed**; mypy and Ruff lint/format passed;
- validation: **32 passed**; mypy and Ruff lint/format passed;
- reputation: **19 passed**; mypy and Ruff lint/format passed;
- ai: **34 passed**; mypy and Ruff lint/format passed;
- api: **49 passed**; mypy and Ruff lint/format passed;
- validation benchmark smoke: **7/7**, including explicit reporting of one
  undetected-collusion case;
- reputation benchmark smoke: **7/7**, zero numeric estimates and one reported
  undetected-coordination case;
- AI benchmark smoke: **7/7**, zero false review-ready outputs;
- API benchmark smoke: **7/7** structural boundary checks;
- security: **30 passed**; mypy and Ruff lint/format passed;
- security benchmark smoke: **7/7** structural boundary checks;
- economics: **25 passed**; mypy and Ruff lint/format passed;
- economics benchmark smoke: **8/8** contract cases, eight abstentions, zero
  amounts, and two explicitly reported undetected attack scenarios;
- governance: **23 passed**; mypy and Ruff lint/format passed;
- governance benchmark smoke: **9/9** contract cases, nine deferrals, zero
  automatic executions, and two explicitly reported undetected capture cases;
- root integration and fixture suites: **28 passed**;
- forward/reverse imports and public-export integrity: **21 packages and 383
  exports passed**.

The repository gate executed **1,021 passing tests**: 993 module tests and 28
root integration/benchmark tests.

## Remaining risks

- Fixture corpora are curated conformance evidence, not representative
  scientific-validity or population-quality evidence.
- Retrieval mean judged Recall@k remains 0.7381 over seven curated queries and
  has zero recall on the semantic-paraphrase fixture.
- Context comparison is exact and conservative; downstream consumers must not
  reinterpret `CONTEXT_MISMATCH` as claim contradiction.
- Ontology is a bounded SHACL-flavoured subset; evidence and model baselines
  preserve declarations rather than infer scientific adequacy.
- Reasoning remains limited to the documented Horn, binary evidence-update,
  grounded Dung, and lossless-composition baselines.
- SQLite is a bounded single-node adapter without deployment backup,
  encryption, replication, network concurrency, or online-migration policy.
- Durable downstream codecs require explicit complete allowlists and stable
  versions while history references them.
- Cursor payloads are authenticated but not encrypted; deployment adapters
  still own key rotation, expiry, revocation, and distributed replay controls.
- Security reference resolution and authorization are injected contracts; the
  repository does not yet supply a distributed policy backend, detector, or
  red-team execution service.
- Economics persistence is a bounded in-memory reference plus the generic
  storage boundary; no storage-owned durable economics codec, payment rail,
  budget authority, or production mechanism exists.
- Governance persistence is a bounded in-memory reference plus the generic
  storage boundary; there is no storage-owned durable governance codec,
  constitutional authority backend, electorate, quorum, delegation, veto,
  emergency procedure, or execution adapter.
- The closed `IdKind` taxonomy and stable-anchor `ProvenanceRef` shape require
  ADR-backed migrations if shared semantics change.

## Recommended next repair task

No completed module currently requires repair. Before broad cross-module
hardening, define one ADR-backed policy for UTC timestamps and control/format
character validation, including migration compatibility for early records.
Independently, define a version-pinned resolved-outcome contract before adding
numeric reputation or any non-zero economics mechanism, and benchmark semantic
retrieval/citation entailment before changing novelty or AI behavior. Before
activating governance, specify constitutional authority, electorate/quorum,
minority protection, conflict handling, appeals, and recovery in a new ADR;
retain the current non-executing v1 history.
