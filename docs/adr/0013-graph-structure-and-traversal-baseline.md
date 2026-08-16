# ADR 0013: Graph Structure and Traversal Baseline

## Context
The `graph` module owns typed graph structure, traversal contracts, and
transformations. Its primary objects (Node, Edge, Path, Subgraph, Query) had no
stable identity kinds in the `core` IdKind vocabulary, which is documented as
covering "the domain objects named across the CEG module map" (docs/MODULE_MAP.md
lists graph's node, edge, path, subgraph). Traversal and transformation need a
deterministic, auditable baseline over immutable inputs, consistent with the
sibling-module baselines (context comparison ADR 0008, evidence assessment
ADR 0010, models approximation ADR 0011).

## Decision

### Core contract extension (impact note)
Extend `core.IdKind` with `NODE`, `EDGE`, `PATH`, `SUBGRAPH`, `QUERY`, and
`GRAPH` so graph records carry stable identities. This is a backward-compatible
enum extension to a shared interface that is designed to enumerate domain-object
kinds across modules; existing kinds and semantics are unchanged. It is recorded
here as the required impact note before the cross-module change (graph AGENTS.md:
"Contract changes require an impact note before code changes"). No other core
contract changes.

### Value types
`Node`, `Edge`, `Graph`, `Path`, `Subgraph`, and `Query` are immutable,
versioned, provenance-bearing records (`GraphObject` envelope) carrying identity,
version, provenance, timestamp, and optional uncertainty. Edge relation types are
ontology `Term` records, never free strings (docs/KNOWLEDGE_GRAPH.md). Structural
integrity is enforced by construction: graph node/edge identities are unique and
every edge endpoint references a node present in the graph.

A `Node` that represents an upstream domain object stores both its stable `Id`
and exact `Version`; neither field may appear without the other. An `Edge` that
names its producing derivation likewise stores a canonical `DERIVATION` Id and
exact version rather than an untyped string. Graph consumes only these core
values and does not import the provenance module, preserving dependency
direction while keeping resolution unambiguous.

### Traversal baseline
`traverse(graph, query, activity)` enumerates every simple (directed, no repeated
node) walk from `query.start` with at most `query.max_depth` edges, in
deterministic order (outgoing edges by edge Id value), returning a
`TraversalResult` carrying the `Path` records. Dependency is not assumed acyclic
(KNOWLEDGE_GRAPH.md): cycles are handled by restricting paths to simple walks. A
trivial one-node path is a valid result. Resource exhaustion raises a typed
`ResourceLimitError`, never silence.

### Transformation baseline
`induce_subgraph(graph, node_ids, activity)` projects the graph onto a selected
set of NODE-kind Ids, keeping exactly the edges whose endpoints are both
selected, returning a `SubgraphResult` carrying the induced `Subgraph`. The
projection is a derived, reproducible, non-canonical view that never mutates the
source graph (KNOWLEDGE_GRAPH.md: derived indexes are reproducible and
non-canonical). Selecting a node absent from the graph is a typed input failure,
not silent filtering. Selected nodes are canonicalized by ID value before they
are stored, so order-independent projection identity never addresses two
different tuple representations.

### Auditable identities and activities
Derived result/projection/path Ids are bounded sha256 digests binding the
activity Id/version and the input graph/query (or sorted selection for
projections), so distinct revisions and comparisons never collapse and long Ids
cannot overflow the core limit (DoS guard). Traversal and transformation run
under distinct `TraversalActivity` / `TransformActivity` records carrying
method/version/provenance/time, and must not share an input's provenance
reference (audit boundary).

Public result constructors enforce their structured envelopes: traversal paths
have unique IDs, begin at the declared start, and carry the result activity's
version/provenance; an induced subgraph carries the result's version and
provenance. This prevents manually constructed results from contradicting the
same invariants guaranteed by the baseline functions.

## Alternatives
Undirected traversal, weighted/ranked path selection, and non-simple walks were
rejected as guessing semantics; the equality/deterministic baseline is the
documented starting point, and aggregation/ranking remain open benchmark targets.

## Consequences
Graph results carry provenance, versions, and identities; abstention (e.g. an
empty path set) is a valid result and never equated with a truth verdict
("unknown is valid"). The core IdKind extension is backward-compatible and
covered by the graph dependency-boundary and core-integration tests.

## Research basis
CEG baseline decision; RDF/property-graph structure and traversal are
interoperability targets [W3C-RDF12-2026; W3C-OWL2-2012; W3C-SHACL-2017]; causal
relations are never inferred from correlation [PEARL-2009].

## Revisit conditions
A benchmark (EXAMPLES.md fixtures) shows the simple-path / induced-subgraph
baseline misclassifies a needed traversal or projection; then aggregation,
ranking, and canonical-form decisions become open.
