# CEG Completed-Module Integration Audit

Date: 2026-08-15

## Overall status

**PASS_WITH_ISSUES.** The implemented boundaries of all eight audited modules
pass unit, type, lint, format, and integration gates after the small graph
repairs documented below. No confirmed implementation defect requires a
substantial follow-up. `PARTIAL` statuses identify staged benchmark/golden-
fixture work, not a failure of the bounded deterministic baseline.

| Module | Status | Readiness | Verified basis |
|---|---|---|---|
| `core` | PASS | READY | Canonical IDs, versions, epistemic values, provenance refs, and typed errors; no dependencies; 68 tests |
| `ontology` | PASS | READY | Versioned vocabulary/constraints and structured validation boundary; imports only core; 74 tests |
| `provenance` | PASS | READY | Immutable revision histories, exact/latest/history queries, typed stale policy, pinned derivations; imports only core; 57 tests |
| `context` | PARTIAL | READY | Ontology-backed dimensions and deterministic comparison integrate correctly; benchmark staged; 64 tests |
| `evidence` | PARTIAL | READY | Observation/copy/assessment revisions and structured dependence preserved; benchmark/golden fixtures staged; 75 tests |
| `models` | PARTIAL | READY | Assumptions, ontology terms, full contexts, and approximation revisions preserved; benchmark staged; 48 tests |
| `graph` | PARTIAL | READY | Typed structure, traversal, transformation, exact upstream references, and eight-module integration pass; benchmark staged; 112 tests |
| `storage` | PASS | READY | Immutable records/events/blobs, verified exact-revision snapshots, revision-aware reference and SQLite adapters, transactions, migrations, authorization, versioned codecs, benchmark, and durable eight-module manifest round-trip; 51 tests |

## Dependency and ownership audit

The implemented production graph is unidirectional and cycle-free:

```text
core ---> ontology ---> context ---> models
  |          |
  |          +---------------------> graph
  +---------> graph
  +---------> provenance
  +---------> evidence
  +---------> storage
```

- `core` has no upstream package.
- `ontology` and `provenance` import only `core`.
- `context` imports `core` and `ontology`.
- `models` imports `core`, `ontology`, and `context`.
- `graph` imports only `core` and `ontology`.
- `evidence` currently imports only `core`, an allowed subset of the module
  map's declared upstream set. Provenance resolution remains an integration or
  storage responsibility rather than a reversed production dependency.
- `storage` imports only `core`; it accepts domain values structurally as
  immutable payloads and does not reverse dependencies into domain modules.
- Dependency scans found no imports from downstream reasoning/retrieval,
  validation, economics, governance, API, concrete storage, notebooks,
  simulations, or research code.

Module-local object envelopes, activities, and `Uncertainty` values duplicate
some structure intentionally to avoid forbidden dependency coupling. They are
not treated as interchangeable domain types. Canonical cross-module values are
the `core` IDs, versions, provenance references, relations/errors/epistemic
states, ontology vocabulary records, and complete context records.

## Boundary preservation verified

- **Stable identity and revisions:** constructors enforce canonical `IdKind`
  values. Ontology validation, context comparison, evidence assessments,
  model approximation, provenance history, graph nodes, graph derivations,
  graph/query results, and activity-derived identities retain exact versions.
  Storage records require identified/versioned payloads to match their
  envelopes and expose exact/latest/history revision queries.
- **Context:** ontology properties identify context dimensions; ontology terms
  identify definitions and assumptions; model predictions/validity domains
  preserve complete `Context` records. Graph nodes point to exact context,
  evidence, and model revisions rather than stable IDs alone.
- **Ontology:** graph edge relations carry full versioned/provenance-bearing
  ontology `Term` records; labels are never used as canonical relation IDs.
- **Provenance:** every record/result carries a `ProvenanceRef`; integration
  resolves stable anchor IDs explicitly. Provenance derivations pin exact
  entity/activity revisions. Graph edges carry the canonical derivation ID and
  version without importing the provenance module.
- **Persistence:** storage retains complete immutable domain payloads, rejects
  mutable or mismatched envelopes, preserves provenance/uncertainty, verifies
  blob metadata immutability, and recomputes canonical snapshot digests.
- **Activities/results:** validation, comparison, evidence/model assessment,
  graph traversal, and graph transformation have distinct activity IDs,
  versions, methods, provenance, and timestamps. Graph result constructors now
  reject paths/subgraphs whose activity envelopes contradict the result.
- **Errors and abstention:** malformed inputs, missing provenance, unsupported
  semantics, stale versions, adversarial replays, and resource limits remain
  typed core failures. `UNKNOWN`, `UNDERSPECIFIED`, unresolved states, absent
  lookups, and empty bounded results remain valid abstentions rather than truth
  guesses.
- **Epistemic separation:** evidence bearing, dependence, contextual
  compatibility, model approximation, graph reachability, probability, and
  validation outcomes remain distinct concepts; none is promoted to universal
  truth or an economic score.

## Integration problems found and fixes applied

1. **Graph node targets lost upstream revisions.** Added paired
   `Node.entity`/`entity_version` validation so context/evidence/model targets
   identify exact immutable revisions.
2. **Graph derivation links were untyped strings.** Replaced them with paired
   canonical `DERIVATION` IDs and `Version` values. This preserves provenance
   lineage without adding a forbidden graph-to-provenance import.
3. **Order-independent subgraph IDs could address order-dependent content.**
   Canonicalized selected node tuples before building the `Subgraph`, making
   identity and stored representation consistent.
4. **Public graph results accepted contradictory nested values.** Traversal
   results now require unique path IDs, the declared start node, and matching
   result/path version and provenance. Subgraph results require matching
   result/subgraph version and provenance.
5. **Graph helper queries silently accepted malformed IDs.** `node_by_id` and
   `edges_from` now reject non-`NODE` inputs with `MalformedInputError`.
6. **Graph was absent from the repository integration contract.** Added graph
   to the integration `PYTHONPATH` and the completed-module scenario covering
   ontology relation identity, complete context/model values, evidence/model
   target revisions, provenance derivation revisions, traversal, canonical
   projection, and resolvable anchors.
7. **Storage public records deferred identity checks to the adapter.** Added
   canonical `EVENT` and `SNAPSHOT` kinds and constructor validation for events,
   blobs, and snapshots.
8. **Storage could silently mutate semantic history.** Deeply immutable payload
   validation now rejects mutable record/event content; identified/versioned
   payloads must match the persistence envelope; blob replay compares all
   semantic metadata.
9. **Snapshots lacked a latest query and trusted caller digests.** Added
   `latest_snapshot`, canonical structural hashing, digest verification, and
   malformed-content regressions.
10. **Storage was absent from repository verification/integration.** Added the
   storage module gate, storage import path, and persistence/snapshot assertions
   to the completed-module scenario.
11. **Documentation drift.** Updated ADRs 0013/0014, development guidance,
   affected implementation reports, and historical module/test-count references.

No major redesign was performed. The graph traversal and induced-subgraph
semantics remain the accepted deterministic baseline from ADR 0013.

## Regression and integration tests added

- Node entity/version presence and revision preservation.
- Edge derivation kind/version presence and revision preservation.
- Graph helper malformed-ID behavior.
- Order-independent projection identity and identical canonical content.
- Traversal path start/envelope/identity coherence.
- Subgraph/result envelope coherence.
- Eight-module integration across core, ontology, provenance, context,
  evidence, models, graph, and storage.
- Storage immutable payload/envelope validation, blob metadata tamper detection,
  canonical snapshot IDs/digests/latest lookup, and eight-module persistence
  round-trip.

## Verification commands and results

Primary repository gate:

```text
sh scripts/verify_core_ontology.sh
git diff --check
```

Final results:

- core: **68 passed**; mypy and Ruff lint/format passed;
- ontology: **74 passed**; mypy and Ruff lint/format passed;
- provenance: **57 passed**; mypy and Ruff lint/format passed;
- context: **64 passed**; mypy and Ruff lint/format passed;
- evidence: **75 passed**; mypy and Ruff lint/format passed;
- models: **48 passed**; mypy and Ruff lint/format passed;
- graph: **112 passed**; mypy and Ruff lint/format passed;
- storage: **51 passed**; mypy and Ruff lint/format passed;
- eight-module integration: **5 passed**; Ruff lint/format passed.

Total: **554 passing tests**. The models mypy run emits one informational note
about an untyped test function body and reports no errors.

## Remaining risks

- Context, evidence, models, and graph do not yet publish the benchmark
  artifacts requested by their guides. Their deterministic/declarative
  baselines are not presented as empirically validated semantic classifiers.
- Ontology validation is a bounded SHACL-flavoured subset; context comparison
  is exact-value baseline semantics; evidence/model assessments mirror
  declarations rather than infer scientific adequacy or truth.
- Graph `Path` stores node/edge IDs; arbitrary `Path` construction cannot prove
  edge connectivity without a `Graph`. The producing traversal validates
  connectivity, and the limitation remains documented.
- Caller-supplied datetimes may be naive. Most non-ID external text is bounded
  but does not uniformly reject Unicode control/format characters.
- Core `ProvenanceRef` identifies a stable anchor rather than an exact anchor
  revision. Exact anchor history is available through provenance queries; a
  repository-wide revision-pinned anchor reference would require a separate
  ADR.
- SQLite now implements the durable ADR 0012/0014 contract for bounded local
  workloads. Network concurrency, backup/restore drills, retention,
  encryption-at-rest, replication, and online migration remain staged.
- Storage payloads intentionally exclude mutable containers and opaque objects;
  durable codecs and schema migration must explicitly preserve the canonical
  snapshot digest contract.
- The closed core ID taxonomy requires an ADR-backed migration when another
  stable domain category is introduced.

## Recommended next repair task

The recommended storage repair has been completed under ADR 0015. The bounded
local durable adapter now implements ADR 0012 histories and ADR 0014 payload/
snapshot semantics with transactions, rollback, provenance-bearing migration
audit, authorization, exact codec compatibility, benchmark evidence, and an
eight-module durable revision-manifest integration test.

Remaining storage work is deployment-oriented: representative concurrent
PostgreSQL/distributed benchmarks, encryption-at-rest integration, retention,
backup/restore drills, and object-body persistence. None blocks another domain
module from using the current local durable contract.
