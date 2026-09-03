# ADR 0018: Retrieval Candidate-Recall Baseline

## Context
The `retrieval` module owns lexical, semantic, graph, citation, and hybrid
candidate retrieval (ceg/retrieval/AGENTS.md). Its primary objects (Query,
Candidate, Ranking, IndexVersion) had no stable identity kinds in the `core`
IdKind vocabulary, which is documented as covering "the domain objects named
across the CEG module map" (docs/MODULE_MAP.md lists retrieval's query,
candidate). Candidate recall needs a deterministic, auditable baseline over
immutable inputs, consistent with the sibling-module baselines (context
comparison ADR 0008, evidence assessment ADR 0010, models approximation
ADR 0011, graph traversal ADR 0013).

## Decision

### Core contract extension (impact note)
Extend `core.IdKind` with `CANDIDATE`, `RANKING`, and `INDEX_VERSION` so
retrieval records carry stable identities. This is a backward-compatible enum
extension to a shared interface that is designed to enumerate domain-object
kinds across modules; existing kinds and semantics are unchanged. It is recorded
here as the required impact note before the cross-module change (retrieval
AGENTS.md: "Contract changes require an impact note before code changes"). No
other core contract changes.

### Value types
`Query`, `Candidate`, `Ranking`, and `IndexVersion` are immutable, versioned,
provenance-bearing records (`RetrievalObject` envelope) carrying identity,
version, provenance, timestamp, and optional uncertainty. A `Candidate` pins the
exact graph revision it recalled (node `Id`, exact `Version`, and source
provenance) and preserves the node's optional entity `Id`/`Version` pair. An
`IndexVersion` records which graph revision a derived index was built from and
how many distinct terms/nodes it covers.

### Candidate-recall baseline
`retrieve(graph, query, activity)` builds a reproducible derived index over the
graph revision (normalized label tokens -> nodes), recalls every graph node
whose label tokens match at least one normalized query term, scores each
candidate by the fraction of query terms matched, and returns a `Ranking`
carrying the ordered `Candidate` records. Terms and labels are normalized
identically (lowercase; labels split on non-alphanumeric runs), so recall is
deterministic. The score is a *recall* match score, never a truth verdict
(docs/AI_ARCHITECTURE.md: retrieval finds candidates; task modules classify
them). Ordering is deterministic: score descending, then recalled node Id value
ascending. An empty candidate set is a valid abstention ("unknown is valid"),
and resource exhaustion is a typed `ResourceLimitError`, never silence.

Lexical recall is the documented starting baseline; semantic, graph, citation,
and hybrid adapters, plus aggregation/ranking tradeoffs, are open decisions
pending benchmark (docs/ROADMAP.md phase 2: "lexical/semantic/graph adapters /
Recall@k"). This ADR does not guess those semantics into the API.

### Auditable identities and activities
Derived index/candidate/ranking Ids are bounded sha256 digests binding the
activity Id/version and the input graph/query revisions (the index is
content-addressed over its term->node mapping), so distinct revisions never
collapse and long Ids cannot overflow the core limit (DoS guard). Recall runs
under a distinct `RetrievalActivity` carrying method/version/provenance/time and
must not share an input's provenance reference (audit boundary).

Public result constructors enforce their structured envelopes: a `Ranking`
requires candidates in canonical order (score descending, node value ascending),
unique candidate/node identities, and an `IndexVersion` naming the same graph
revision. It also records graph provenance, the requested candidate limit, and
the pre-limit match count; `truncated` is derived rather than caller asserted.
Nested index and candidate version/provenance envelopes must match the ranking
activity envelope. A `Candidate` requires a positive recall score and
unique, sorted, normalized lowercase ASCII matched terms. These checks prevent
manually constructed results from contradicting invariants guaranteed by the
baseline function.

## Alternatives
Semantic embeddings, graph-walk recall, citation-aware recall, and weighted
aggregation were rejected as guessing semantics; the deterministic lexical
baseline is the documented starting point, and the adapter/aggregation choices
remain open benchmark targets.

## Consequences
Retrieval results carry provenance, versions, and identities; abstention (an
empty candidate set) is a valid result and never equated with a truth verdict
("unknown is valid"). The core IdKind extension is backward-compatible and
covered by the retrieval dependency-boundary and core/graph-integration tests.

## Research basis
CEG baseline decision; candidate discovery is information-retrieval research
(docs/MODULE_MAP.md), and recall/ranking metrics (Recall@k) are benchmark
targets rather than implemented truth verdicts. Retrieval proposes candidates;
it does not determine truth.

## Revisit conditions
A benchmark (EXAMPLES.md fixtures, ROADMAP phase 2) shows the lexical baseline
misclassifies a needed recall (e.g. semantic paraphrase recall, graph/citation
recall); then adapter, threshold, and aggregation decisions become open.

## Benchmark follow-up

ADR 0017's `ceg-retrieval-recall` v1.0.0 corpus now evaluates nine structural
cases. The lexical contract reproduces exactly with zero boundary-preservation
failures, while seven judged queries have mean Recall@k 0.7381: morphology is
0.5, semantic paraphrase is 0, and candidate truncation is 2/3. These failures
trigger the revisit condition for research experiments, but they do not select
a semantic/graph/citation/hybrid adapter or justify silently changing the
public baseline. Any production semantic change still requires comparative
benchmark evidence and an ADR.

## ADR 0021 migration impact

ADR 0021 makes retrieval source and coverage fields explicit so novelty can
resolve priors without importing graph or losing the upstream trace. Manual
`Candidate` construction now supplies `node_provenance` and a paired optional
`entity`/`entity_version`; manual `Ranking` construction supplies
`graph_provenance`, `candidate_limit`, and `total_matches`. `retrieve` populates
all fields automatically. This is a pre-release constructor migration with no
dependency reversal or change to lexical ranking semantics.
