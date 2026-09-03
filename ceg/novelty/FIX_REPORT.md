# Novelty Cross-Module Trace Contract Follow-up

## Resolution status

**COMPLETE (2026-08-28).** ADR 0021 records the ownership and migration. The
retrieval boundary now exposes exact source/entity revisions and coverage;
novelty owns lossless selection/resolution values and conservative selected
assessment; storage supplies an explicit safe durable codec; validation walks
nested selection provenance; unit, integration, durable-restart, and versioned
corpus regressions are implemented. The original problem/root-cause text below
is retained as the repair record.

## Problem

The bounded exact/context classifier works through its public contract, but the
completed-module integration does not preserve the derivation from a
`retrieval.Ranking` or a `reasoning` result into a novelty prior. The root test
resolves a retrieved graph node and manually constructs `novelty.Candidate`.
The resulting `NoveltyAssessment` pins the claim and context revisions but no
longer identifies the ranking, query, index, graph/node candidate, retrieval
activity, or any reasoning result used to select or interpret that prior.

This is a substantial integration gap because a downstream auditor cannot
distinguish a complete prior search from a truncated, stale, poisoned, or
failed recall merely from the novelty result. An empty or incomplete recall is
correctly not classified as novel, but the provenance of the prior set itself
is still not reconstructible.

## Root cause

`retrieval.Candidate` intentionally identifies an exact graph-node revision,
while `novelty.Candidate` requires an exact claim revision, proposition, and
complete context. Retrieval does not carry the node's entity mapping in its
candidate, and novelty is forbidden from importing graph to resolve it. The
reasoning coordinator deliberately preserves heterogeneous method results and
does not synthesize a novelty relation. ADR 0019 therefore chose a safe bounded
baseline instead of inventing lossy adapters, leaving the declared
reasoning/retrieval inputs unimplemented.

## Required fix

Record a new ADR for a version-pinned prior-selection/claim-resolution contract.
The contract must preserve, without importing graph into novelty:

- the exact retrieval ranking, query, index, graph, node-candidate, and
  retrieval activity revisions and provenance;
- the exact resolved claim revision, proposition, complete context, and the
  resolution activity/provenance that maps the graph node to that claim;
- any reasoning result revision used for paraphrase, entailment,
  contradiction, or approximation, without collapsing its method-specific
  epistemic meaning into a generic score;
- explicit corpus/search coverage and truncation/abstention state, so absence
  of recall never becomes evidence of novelty.

Choose ownership after an impact review. An additive retrieval entity reference
may remove the graph lookup, while a novelty-owned `PriorSet` or adapter value
may retain the complete selection trace. Do not add an ID-only or caller-side
mapping that loses the upstream envelopes.

## Affected modules/interfaces

- `novelty.Candidate`, `NoveltyAssessment`, `assess_novelty`, and/or a new
  prior-selection adapter/port;
- `retrieval.Candidate`, `Ranking`, and `retrieve` if entity revisions are made
  explicit in retrieval output;
- `reasoning.MethodResult` / `CompositeAssessment` only as immutable inputs;
- graph node entity references, context records, storage codecs/adapters, ADR
  0019, the shared fixture corpus, and root integration tests.

## Tests required

- A retrieval ranking reaches novelty with exact ranking/query/index/graph/node
  and claim revisions plus all activity provenance still inspectable.
- Every provenance reference supplied by retrieval, resolution, context
  comparison, reasoning, and novelty resolves through the lineage boundary.
- Candidate caps, empty recall, missing claim mapping, stale node/entity
  revisions, conflicting mappings, and duplicate priors produce typed failure
  or explicit abstention, never `NOVEL_CLAIM`.
- Reasoning-assisted cases retain their original symbolic, probabilistic, or
  argumentation payload and do not reinterpret confidence as novelty/truth.
- In-memory and durable storage round trips preserve the version-pinned trace
  through explicit compatible codecs.
- The versioned retrieval-plus-novelty corpus measures Recall@k, selective
  accuracy, coverage, false novelty, subgroup errors, latency, and resource
  limits with reproducible seeds.
- All eleven module, dependency, type, lint, format, benchmark, and integration
  gates pass.

## Definition of done

Novelty consumes retrieval and, when applicable, reasoning through a documented
lossless public contract; a `NoveltyAssessment` can audit exactly how every
prior was selected and resolved; missing or incomplete coverage remains
explicit abstention; no forbidden dependency or semantic collapse is added;
the ADR, migration notes, fixtures, reports, and full repository gate are
current and green.

## Completion evidence

- `ceg/novelty/tests/test_selection.py`: complete/empty/truncated selection,
  missing/stale/conflicting mappings, reasoning retention, determinism, forged
  coverage, and provenance separation.
- `tests/integration/test_novelty_prior_selection.py`: exact retrieval-to-
  novelty trace plus `ExplicitDomainJsonCodec` SQLite restart round trip and
  missing-codec failure.
- `benchmarks/fixtures/novelty_classification_v1.json` v1.1.0: three combined
  coverage cases with Recall@k and conservative abstention.
- `docs/adr/0021-version-pinned-prior-selection-trace.md`: accepted contract,
  alternatives, migration, and revisit conditions.
