# ADR 0019: Abstaining Exact/Context Novelty Baseline

## Context

The `novelty` module owns auditable multi-stage comparison and novelty
classification, but semantic proposition normalization, cross-logic
entailment, contradiction, approximation, retrieval coverage, and aggregation
remain open research problems. `docs/EXAMPLES.md` names exact duplicate,
paraphrase, lemma, new claim, refinement, contradiction, context mismatch, and
approximation as distinct fixtures. Treating unequal strings or an empty
retrieval result as proof of novelty would silently turn absence of evidence
into an epistemic verdict.

The local contract allows context, reasoning, retrieval, and ontology inputs.
The current retrieval `Ranking` pins graph-node revisions but not the node's
claim entity revision; resolving that mapping requires the graph revision,
which novelty is not allowed to import. The current reasoning coordinator
preserves heterogeneous results but deliberately does not synthesize a
cross-method novelty relation. This ADR does not invent lossy adapters for
either boundary.

## Decision

Implement a reversible, deterministic baseline over immutable `Candidate`
records and a distinct `NoveltyActivity`:

1. Compare exact, ontology-backed `Context` revisions through the public
   `context.compare_contexts` contract under a separate derived context
   activity identity and a caller-supplied, resolvable provenance anchor.
2. Only after scoping, normalize proposition identity by Unicode-preserving
   lowercase plus whitespace collapse.
3. Emit `DUPLICATE` for canonical equality in compatible contexts,
   `REFINEMENT` when the same proposition is placed in a strictly narrower
   candidate context, and `CONTEXT_MISMATCH` for non-joint scopes.
4. Emit `ABSTAIN` for empty priors, under-specified contexts, proposition text
   inequality, broadening, or conflicting pairwise signals. The v1 baseline
   never emits `NOVEL_CLAIM`; a future method version may do so only with
   benchmarked semantic/reasoning and retrieval-coverage evidence.

`Candidate`, `Comparison`, `NoveltyActivity`, and `NoveltyAssessment` are
frozen, versioned, provenance-bearing values. Comparisons pin both claim
revisions, both context revisions, and the complete context-comparison result.
The outer novelty activity and inner context activity must have distinct
identities and provenance. `NoveltyActivity.context_provenance` makes the inner
anchor explicit; novelty never fabricates a dangling `ProvenanceRef`.
Assessments pin ordered prior identities and exact
versions, reject duplicate/replayed revisions, and derive their class from
their comparisons. External text is non-blank, length-bounded, and rejects
Unicode control/format characters; timestamps are timezone-aware; prior count
is bounded.

`NoveltyAssessmentRepository` is a technology-neutral append/exact/history
port. Novelty imports no storage adapter. Benchmark tooling remains external to
production.

`NoveltyActivity.context_provenance` is required from callers. This is a
pre-release correction made by the completed-module audit: an earlier draft
derived a fresh `ProvenanceRef` from a digest without creating a corresponding
lineage anchor, so the reference could not resolve. The activity identity
remains deterministic; only its provenance anchor is supplied explicitly.

## Alternatives

- Unequal normalized strings imply novelty: rejected because paraphrases and
  entailments make this a known false-positive rule.
- Empty prior recall implies novelty: rejected because retrieval failure and
  corpus incompleteness are not global absence.
- Import graph to resolve retrieval candidates: rejected by the documented
  dependency boundary.
- Collapse reasoning confidence, retrieval score, consensus, or credentials
  into a novelty score: rejected because their semantics are not truth or
  novelty.

## Consequences

The baseline has high abstention by design and limited coverage, but it makes
no false novelty claim in unsupported cases. Context, identity, uncertainty,
provenance, activity separation, and exact versions remain visible across the
boundary. Semantic paraphrase, lemma, contradiction, approximation, and novel
claim classification remain explicit follow-up research rather than hidden
heuristics.

Callers must bootstrap/record both the outer novelty activity anchor and the
inner context-comparison anchor before persistence or lineage validation.

No shared identity, persistence, or upstream production contract changes. Core
`CLAIM`, `ACTIVITY`, and `RESULT` kinds already cover the owned records.

## Benchmark evidence

The checksum-pinned CC0 `ceg-novelty-classification` v1.0.0 corpus has ten
curated cases. Contract conformance is 10/10 with zero preservation failures.
Among nine semantic cases, coverage is 4/9, abstention 5/9, selective accuracy
on resolved/reference-labeled cases is 1.0, and false `NOVEL_CLAIM` count is
zero. These are structural fixtures, not population estimates. Calibration is
not applicable because the baseline emits no confidence or probability.

## Revisit conditions

Revisit only after a licensed, independently annotated corpus and comparative
experiments establish a semantics-preserving proposition adapter, an exact
retrieval-node-to-claim boundary, or a method-specific reasoning interpretation.
Any new class emission, threshold, aggregation, or direct dependency requires
an ADR and regression/migration evidence.
