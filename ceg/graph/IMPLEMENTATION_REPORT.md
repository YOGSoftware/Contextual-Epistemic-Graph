# graph Implementation Report

## Status

Implemented to the current milestone: immutable, versioned, provenance-bearing
value types (Node, Edge, Graph, Path, Subgraph, Query, GraphObject, Uncertainty)
plus two deterministic baselines — traversal (`traverse` returning
`TraversalResult` under a `TraversalActivity`) and transformation
(`induce_subgraph` returning `SubgraphResult` under a `TransformActivity`) — with
unit, invariant, edge, failure/adversarial, dependency-boundary, and
core/ontology-integration tests. **Not declared fully complete**: the
Definition-of-Done audit records one NOT IMPLEMENTED item (the benchmark gate),
which is deferred staged work permitted by the module's Implementation Milestones
(step 5 "Benchmark") and Open Decisions sections; no confirmed defect remains.

## Implemented

- `GraphObject` — shared immutable envelope enforcing identity (core `Id`),
  version (`Version`), provenance (`ProvenanceRef`, required), timestamp, and
  optional `Uncertainty` on every graph record and result.
- `Uncertainty` — optional explicit unresolved-reason note; validated non-empty,
  length-bounded.
- `Node` — typed graph vertex with a label and optional, version-pinned
  `entity` reference to a CEG domain object; NODE-kind Id.
- `Edge` — typed, directed relation (source/target NODE-kind Ids) whose type is
  an ontology `Term` (edge types are ontology terms, never free strings), with
  an optional canonical derivation ID/version and label; EDGE-kind Id.
- `Graph` — structural container (unique node/edge identities; every edge
  endpoint must reference a node present in the graph), with `node_by_id` and
  `edges_from` helpers; GRAPH-kind Id.
- `Query` — typed traversal query (start NODE-kind Id + bounded `max_depth`);
  QUERY-kind Id.
- `Path` — typed walk (NODE/EDGE-kind Id sequences, edges = nodes - 1, simple
  paths only); PATH-kind Id.
- `Subgraph` — induced, reproducible projection (unique node/edge identities);
  SUBGRAPH-kind Id.
- `TraversalActivity` / `TraversalResult` / `traverse` — deterministic simple-path
  enumeration from `query.start` up to `query.max_depth`, ordered by edge Id,
  cycle-safe (dependency not assumed acyclic), with bounded digest result/path
  identities and a MAX_PATHS resource bound.
- `TransformActivity` / `SubgraphResult` / `induce_subgraph` — deterministic,
  reproducible subgraph induction over a selected node set (kept edges whose
  endpoints are both selected), order-independent projection identity, and
  MAX_SELECTED resource bound.
- Dependency-boundary contract test scanning package imports (`core`,
  `ontology`, and stdlib only).

## Files Changed

- `ceg/core/core/ids.py` — added `NODE`, `EDGE`, `PATH`, `SUBGRAPH`, `QUERY`,
  `GRAPH` IdKinds (necessary, backward-compatible contract extension; impact
  note in ADR 0013).
- `ceg/graph/graph/__init__.py` — package exports and `__all__`.
- `ceg/graph/graph/object.py` — `GraphObject` envelope.
- `ceg/graph/graph/uncertainty.py` — `Uncertainty`.
- `ceg/graph/graph/node.py` — `Node`.
- `ceg/graph/graph/edge.py` — `Edge`.
- `ceg/graph/graph/graph_.py` — `Graph`.
- `ceg/graph/graph/query.py` — `Query`.
- `ceg/graph/graph/path.py` — `Path`.
- `ceg/graph/graph/subgraph.py` — `Subgraph`.
- `ceg/graph/graph/traversal.py` — `TraversalActivity`, `TraversalResult`,
  `traverse`.
- `ceg/graph/graph/transform.py` — `TransformActivity`, `SubgraphResult`,
  `induce_subgraph`.
- `ceg/graph/tests/` — `conftest.py`, `test_node.py`, `test_edge.py`,
  `test_graph.py`, `test_query.py`, `test_path.py`, `test_subgraph.py`,
  `test_uncertainty.py`, `test_traversal.py`, `test_transform.py`,
  `test_core_integration.py`, `test_dependencies.py`.
- `ceg/graph/pyproject.toml` — package metadata and pytest config
  (`pythonpath` includes `.`, `../core`, `../ontology`).
- `scripts/verify_core_ontology.sh` — added a graph gate block to the repository
  verification runner.
- `docs/adr/0013-graph-structure-and-traversal-baseline.md` — records the
  baseline decisions and the core IdKind extension (docs/ADR current).

## Public Interfaces

Exported from `graph` (`__init__.py` `__all__`):

- `GraphObject(id, version, provenance, timestamp=None, uncertainty=None)`.
- `Uncertainty(reason)`.
- `Node(id, version, provenance, *, label, entity=None, entity_version=None,
  timestamp=None, uncertainty=None)`.
- `Edge(id, version, provenance, *, source, target, relation: ontology.Term,
  derivation=None, derivation_version=None, label=None, timestamp=None,
  uncertainty=None)`.
- `Graph(id, version, provenance, *, nodes=(), edges=(), label=None, ...)`.
- `Query(id, version, provenance, *, start, max_depth, ...)`.
- `Path(id, version, provenance, *, nodes, edges, ...)`.
- `Subgraph(id, version, provenance, *, nodes, edges, ...)`.
- `TraversalActivity(id, method, version, provenance, ...)`.
- `TraversalResult(id, graph, graph_version, start, query, query_version, paths,
  activity, method, version, provenance, ...)`.
- `traverse(graph: Graph, query: Query, activity: TraversalActivity)
  -> TraversalResult`.
- `TransformActivity(id, method, version, provenance, ...)`.
- `SubgraphResult(id, graph, graph_version, subgraph, activity, method, version,
  provenance, ...)`.
- `induce_subgraph(graph: Graph, node_ids, activity: TransformActivity)
  -> SubgraphResult`.

Every value is a frozen dataclass (`kw_only=True` subclasses), carrying identity,
version, provenance, timestamp, and optional uncertainty.

## Important Decisions

- **Value-type discipline**: graph holds immutable, versioned, auditable semantic
  value records; no persistence/storage in graph (storage module owns adapters)
  and no business logic in core.
- **Core IdKind extension (contract change)**: NODE/EDGE/PATH/SUBGRAPH/QUERY/GRAPH
  added to `core.IdKind` because the enum is documented to cover domain objects
  across the module map and graph's were absent. Backward-compatible; recorded as
  an impact note in ADR 0013 with the graph core-integration test.
- **Edge types are ontology terms, not free strings**: `Edge.relation` is an
  ontology `Term` record carrying its own identity/version/provenance
  (KNOWLEDGE_GRAPH.md); a raw string relation is a typed failure.
- **Upstream references pin revisions**: node targets and edge derivations
  preserve both stable IDs and exact versions. Derivations use the canonical
  `DERIVATION` kind rather than an untyped string; graph avoids importing the
  provenance module by carrying core ID/version values.
- **Deterministic traversal baseline**: simple (directed, no repeated node) paths
  up to `max_depth`, ordered by edge Id; dependency is not assumed acyclic
  (cycles handled by simple-path restriction). A trivial one-node path is valid.
- **Abstention over guessing**: an empty path set is a legitimate result (not an
  error), and resource exhaustion is a typed `ResourceLimitError`, never silence
  ("unknown is valid").
- **Auditable identities**: derived result/path/projection Ids are bounded sha256
  digests binding activity + input graph/query (or sorted selection for
  projections), so revisions/distinct traversals never collapse and long Ids
  cannot overflow the core limit (DoS guard). Projection identity is
  order-independent over the selected node set.
- **Distinct activity**: `TraversalActivity`/`TransformActivity` carry
  method/version/provenance/time and must not share an input's provenance
  reference (audit boundary).
- **Reproducible projection**: induced subgraphs are derived, non-canonical
  indexes that never mutate the source graph (KNOWLEDGE_GRAPH.md). Selected
  nodes are stored in canonical ID order so equal projection IDs cannot address
  different tuple content.
- **Structured results validate coherence**: traversal paths must have unique
  IDs, start at the declared node, and share result version/provenance;
  subgraphs must share their result version/provenance.
- **External text untrusted**: all external strings validated (non-empty str) and
  length-bounded; resource limits (max nodes/edges/depth/paths/selection) guard
  denial-of-service.

## Dependency Assumptions

- Consumes `core` and `ontology` as documented by `docs/MODULE_MAP.md`. No
  forbidden downstream, economics, governance, storage, API, research, notebook,
  or simulation imports — enforced by `test_dependencies.py`.
- Results are consumed by reasoning and retrieval (not implemented yet); the
  core IdKind extension is the only cross-module contract change and is recorded
  in ADR 0013.
- Verification reuses the `context` module venv (which has pytest/mypy/ruff and
  resolves `core`/`ontology` on `pythonpath`), following the `models`-module
  precedent in `scripts/verify_core_ontology.sh`.

## Tests Added

- `test_node.py`, `test_edge.py`, `test_graph.py`, `test_query.py`,
  `test_path.py`, `test_subgraph.py`, `test_uncertainty.py` — value-type
  invariants: normal construction, malformed (empty/non-str), adversarial (wrong
  types, wrong Id kinds, bool depth), resource-limit, immutability, structural
  integrity (edge endpoints in graph, uniqueness, walk shape, simple paths).
- `test_traversal.py` — traversal behavior (path enumeration/order, zero depth,
  cycle safety, isolated start, determinism, result identity binds
  activity/versions, envelope preserved), failures (absent start, wrong types,
  shared provenance, resource-limit explosion via complete DAG), and
  `TraversalResult` value invariants.
- `test_transform.py` — induction behavior (kept/dropped edges, empty selection,
  order-independent identity, determinism, projection never mutates source),
  failures (wrong types, absent/repeated selection, shared provenance,
  resource-limit), and `SubgraphResult` value invariants.
- `test_core_integration.py` — cross-module contract with core (canonical types,
  typed failures, envelope) and ontology (edge relation is a Term).
- `test_dependencies.py` — dependency-boundary import scan.

## Verification Commands

Run from `ceg/graph` using the shared `context` venv (per-module gate pattern in
`scripts/verify_core_ontology.sh`):

```text
../context/.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core:../ontology ../context/.venv/bin/python -m mypy \
  --cache-dir=/tmp/ceg-graph-mypy graph tests
../context/.venv/bin/python -m ruff check --no-cache graph tests
../context/.venv/bin/python -m ruff format --check --no-cache graph tests
```

The repository runner `scripts/verify_core_ontology.sh` executes these graph
gates plus every other completed module and the eight-module integration contract.

## Verification Results

- `pytest`: **112 passed** (unit, invariant, edge, failure/adversarial,
  dependency-boundary, core/ontology-integration).
- `mypy`: **Success: no issues found in 23 source files**.
- `ruff check`: **All checks passed** (C408 dict-literal rewrites applied).
- `ruff format --check`: **23 files already formatted**.
- Cross-module integration: **PASS** — `sh scripts/verify_core_ontology.sh` is
  green end-to-end, including graph/storage gates and the eight-module
  integration contract (5 tests; **544 total tests**).

## Known Limitations

- **Benchmark gate NOT IMPLEMENTED**: no graph benchmark (dataset/version/
  license, baseline, metrics, confidence intervals, CI) exists. The KNOWLEDGE_GRAPH
  and EXAMPLES.md graph semantics are encoded as documented behavior, not a
  loadable golden-fixture file. Thresholds, aggregation, ranking, and
  performance tradeoffs remain open per AGENTS.md Open Decisions.
- External text (`Node.label`, `Edge.derivation/label`, `Graph.label`) is
  length-bounded and validated but does not reject control/format characters the
  way core `Id` does (a hardening consistency gap, consistent with the sibling
  modules context/evidence).
- `GraphObject.timestamp` accepts naive datetimes while `_now()` produces aware
  UTC, so mixed-awareness is possible (consistent with siblings).
- `Path` stores edge/node Ids, so edge-to-node connectivity is guaranteed by the
  producing traversal baseline rather than verified in the `Path` constructor
  (documented invariant).

## Deferred Work

- Benchmark (Implementation Milestone 5): dataset/version/license, split,
  baseline, metrics, confidence intervals, calibration, resource cost,
  subgroup/error analysis, reproducible seeds.
- Cross-module integration tests once reasoning/retrieval modules are
  implemented (graph -> reasoning, retrieval contract).
- Aggregation / ranking / canonical-form (RDF vs property-graph) decisions
  pending benchmark (KNOWLEDGE_GRAPH.md open decisions).
- Control-character rejection for external text; naive-timestamp rejection.

## Contract Changes

- `core.IdKind` extended with `NODE`, `EDGE`, `PATH`, `SUBGRAPH`, `QUERY`,
  `GRAPH` (backward-compatible enum extension). This is the impact-noted
  cross-module contract change, recorded in `docs/adr/0013-graph-structure-and-traversal-baseline.md`
  per graph AGENTS.md ("Contract changes require an impact note before code
  changes"). Core tests remain green; the graph core-integration test covers the
  new kinds.
- No change to downstream consumers (reasoning, retrieval are not yet
  implemented); the traversal/transformation baselines are documented CEG
  decisions recorded in ADR 0013.

## Security Notes

- All external text treated as untrusted: validated (non-empty str) and
  length-bounded; resource limits (max nodes/edges/depth/paths/selection) guard
  denial-of-service, including traversal path explosion.
- The derived result/projection/path Ids use bounded sha256 digests over
  immutable inputs (no secrets), preventing id-length overflow and result-identity
  collision for long/adversarial ids.
- Dependency-boundary test enforces no forbidden imports; provenance is required
  on every record and result (missing provenance is a typed failure). Adversarial
  cases covered: wrong types, wrong Id kinds, duplicate identities, bool depth,
  absent/repeated selections, shared provenance, oversized inputs, path explosion.

## Definition-of-Done Audit

Per `ceg/graph/AGENTS.md` Definition of Done:

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | All domain objects exported via `__init__.py` `__all__`; `traverse` returns `TraversalResult` and `induce_subgraph` returns `SubgraphResult`; 112 tests pass |
| Tests and benchmark gates pass | PASS (tests) / NOT IMPLEMENTED (benchmark) | 112 tests green (unit/invariant/edge/failure/adversarial/dependency-boundary/core-integration); no graph benchmark exists — deferred staged work per Milestones 5 / Open Decisions |
| Provenance/failures are visible | PASS | `GraphObject` requires `ProvenanceRef` (`MissingProvenanceError`); typed failures `MalformedInputError`/`ResourceLimitError`/`MissingProvenanceError`; `Uncertainty` on abstention; activities carry method/version/provenance/time |
| docs/ADR are current | PASS | `docs/adr/0013` records the traversal/transformation baselines and the core IdKind contract extension |
| No forbidden dependency or cross-module redesign | PASS | `test_dependencies.py` import scan green; only core + ontology + stdlib imported; no downstream/economics/storage; the core IdKind change is a documented, backward-compatible extension, not a redesign |

Milestones (AGENTS.md): value types (2) PASS, minimal baseline (3) PASS,
invariants/adversarial tests (4) PASS, terms-and-fixtures (1) PARTIAL (design
docs read; EXAMPLES.md graph semantics documented but not wired as loadable
golden fixtures), benchmark (5) NOT IMPLEMENTED, document limitations + stabilize
contract (6) PASS (docstrings, ADR 0013, and this report).
