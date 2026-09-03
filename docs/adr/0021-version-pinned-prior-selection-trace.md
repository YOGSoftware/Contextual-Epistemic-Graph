# ADR 0021: Version-Pinned Retrieval-to-Novelty Prior Selection

## Status

Accepted for the lossless prior-selection repair on 2026-08-28.

## Context

ADR 0019 deliberately refused to infer novelty from an empty retrieval result
or to import graph into novelty. The first integration fixture therefore
resolved a recalled graph node into a novelty candidate in caller code. That
mapping retained the claim and context revisions but discarded the ranking,
query, index, node candidate, retrieval activity, source provenance,
coverage/truncation state, and any reasoning result used to interpret the
prior. A later auditor could not distinguish a complete scoped search from a
stale, truncated, poisoned, or failed one.

Retrieval already receives the complete graph, query, node, and activity
records. Novelty is allowed to consume retrieval and reasoning, while storage
must remain independent of every domain package. The repair must therefore
make source references explicit at the retrieval boundary, put the semantic
claim-resolution contract in novelty, and use an explicitly configured safe
codec at the durable boundary.

## Decision

### Retrieval source references and coverage

`retrieval.Candidate` carries the recalled node's exact ID, version,
provenance, and optional entity ID/version. An entity reference is optional
because graph nodes may legitimately be structural; novelty prior resolution
requires a CLAIM-kind entity and rejects a missing mapping.

`retrieval.Ranking` additionally carries graph provenance, the requested
candidate limit, and the total number of lexical matches before truncation.
Its `truncated` property is derived from those immutable counts. The complete
`retrieval.Query`, `RetrievalActivity`, candidate records, and `IndexVersion`
remain available to the downstream selection value.

### Novelty-owned selection and resolution

Novelty owns four additive values and two commands:

- `PriorSelectionActivity`: the distinct activity that resolves retrieval
  candidates into claim records;
- `ResolvedPrior`: one complete retrieval candidate paired with the exact
  novelty claim/proposition/context record it resolves;
- `SelectionCoverage`: `EMPTY`, `COMPLETE`, or `TRUNCATED`, always scoped to
  one recorded graph/query execution and never presented as global corpus
  completeness;
- `PriorSelection`: the complete ranking, query, retrieval activity, ordered
  resolutions, optional full `CompositeAssessment` reasoning payloads,
  derived coverage, and resolution activity envelope;
- `select_priors`: validates and constructs the lossless selection;
- `assess_selected_novelty`: assesses exactly the claims retained by the
  selection and embeds the selection in `NoveltyAssessment`.

Resolution is exact and version-pinned. Missing entity mappings, missing claim
records, stale claim revisions, conflicting mappings, unrelated reasoning,
replayed identities, and activity-provenance reuse are typed failures. The
contract never converts retrieval scores or reasoning payloads into novelty or
truth.

A truncated selection always produces `ABSTAIN`, even if its retained
pairwise comparisons would otherwise classify the candidate. This makes
incomplete search coverage explicit. An empty selection also abstains. A
complete selection uses ADR 0019's unchanged exact/context classifier.

The existing `assess_novelty(candidate, priors, activity)` command remains for
explicit caller-supplied prior sets and existing fixtures. Its assessment has
`prior_selection=None`; callers must use the new command when priors derive
from retrieval.

### Durable codec

Storage adds `ExplicitDomainJsonCodec`, configured with an immutable mapping
from stable application tags to explicitly allowed dataclass and enum types.
Persisted data can instantiate only those pre-registered types; the codec does
not import a class named by data, use pickle, or reflectively discover domain
packages. Its name/version remains the durable compatibility key required by
ADR 0015, and the payload embeds a schema fingerprint so a mismatched explicit
registry fails rather than decoding under a different contract.

Applications register every nested retrieval, context, ontology, reasoning,
and novelty type needed by their payload. Removing the codec version or
changing its registered schema causes a typed compatibility failure.

## Migration and impact

This is a pre-release breaking constructor migration for retrieval-owned result
values:

- manual `retrieval.Candidate` construction must supply `node_provenance` and,
  when present, a paired `entity`/`entity_version`;
- manual `retrieval.Ranking` construction must supply `graph_provenance`,
  `candidate_limit`, and `total_matches`;
- `retrieve` populates every new field automatically.

`NoveltyAssessment.prior_selection` is additive and defaults to `None` for
legacy explicit-prior assessments. Retrieval-derived callers migrate from
manual graph-node conversion to `select_priors` followed by
`assess_selected_novelty`. Validation continues to preserve the complete
assessment and now resolves every provenance reference nested in a selection.

No new `core.IdKind` is required: selection activities use `ACTIVITY`; prior
selection results use `RESULT`. No production dependency is reversed.
Retrieval still imports only core/ontology/graph; novelty now exercises its
documented retrieval/reasoning inputs; storage remains core/stdlib only.

## Alternatives

- Keep caller-side graph resolution and add IDs to the assessment: rejected
  because IDs alone still lose source envelopes, coverage, and provenance.
- Import graph into novelty: rejected by the module map and because retrieval
  already owns candidate discovery.
- Treat candidate-cap truncation as complete enough: rejected because absence
  outside the retained set would remain invisible.
- Collapse reasoning confidence or retrieval score into a novelty score:
  rejected because their epistemic meanings differ.
- Pickle or data-directed class imports for durable round trips: rejected as
  unsafe and compatibility-opaque.

## Consequences

Retrieval result constructors are more explicit, and retrieval-derived novelty
requires a recorded resolution activity. In return, every prior can be traced
from graph/query execution through node/entity resolution and optional
reasoning to the final assessment. Missing and truncated coverage is visible
and conservative. Durable round trips require deliberate type registration,
but never execute a type selected by untrusted payload data.

## Tests and benchmark evidence

Required regressions cover exact source/revision preservation, provenance
resolution, complete/empty/truncated coverage, missing/stale/conflicting claim
mappings, reasoning-payload preservation, deterministic replay, explicit-codec
restart compatibility, missing/mismatched codec failure, and the full
repository gate. The versioned novelty fixture corpus includes combined
retrieval-plus-novelty cases and reports classification, abstention, coverage,
false novelty, preservation, latency, and resource costs separately.

## Revisit conditions

Revisit only if representative experiments justify a different retrieval
adapter, coverage model, or method-specific reasoning interpretation. Never
weaken exact revisions, source provenance, explicit truncation, abstention, or
safe codec registration.
