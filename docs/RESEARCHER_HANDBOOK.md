# Researcher Handbook

## Part I — What CEG represents

| Concept | Meaning in CEG | Owner |
|---|---|---|
| Entity | A stable, versioned thing that can participate in provenance | provenance/core identity |
| Claim | A claim identity plus application content, context, evidence, and exact dependencies | core identity; composed by applications/ceg.CEG |
| Context | Applicability dimensions and definitions | context with ontology vocabulary |
| Evidence | An interpretation of a separately recorded observation as bearing on a claim | evidence |
| Model/theory | Assumptions, parameters, predictions, validity domain, and optional approximation | models |
| Epistemic state | Typed categorical, probabilistic, interval, argument, or unresolved state | core |
| Provenance | Separate entities, activities, anchors, and exact derivation revisions | provenance |
| Reasoning | A bounded method result over explicit graph/context/evidence/model inputs | reasoning and its strategy packages |

Read [CONTEXTUAL_EPISTEMIC_GRAPH.md](CONTEXTUAL_EPISTEMIC_GRAPH.md) for the
research model, [MATH.md](MATH.md) for formalization, and
[PAPERS.md](PAPERS.md) for the research map.

## Part II — Installation and verification

Use the Clone command supplied by the repository host, enter the checkout, and
run:

~~~bash
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python -c "from ceg import CEG; print(CEG)"
.venv/bin/python examples/01_quickstart.py
~~~

Python 3.10 or newer is required. The default setup is offline and has no
runtime dependency download. Pass --dev to install pinned contributor tools
from requirements-dev.txt. Use CEG() for ephemeral in-memory work, or
CEG("study.sqlite3", provenance_label="study-name") for local durable mode.
There is no required configuration file, server, account, or API key.

The authoritative repository verification is:

~~~bash
sh scripts/verify_core_ontology.sh
~~~

It uses the module-local development environments already present in this
checkout. See [DEVELOPMENT.md](DEVELOPMENT.md) when recreating contributor
environments.

## Part III — Five-minute claim

The shortest complete path is [examples/01_quickstart.py](../examples/01_quickstart.py):
create an entity, submit content, define the applicability context, attach a
source observation as evidence, query candidates, print an explanation, and
reopen history. [QUICKSTART.md](QUICKSTART.md) gives the copyable version.

CEG helps study contextual knowledge; it does not decide truth. The useful unit
is an inspectable record: identity and revision, content, applicability
context, source and activity provenance, evidence links, dependencies,
uncertainty, and method-specific outcomes.

## Select the right interface

Use from ceg import CEG for local claim-centered studies. It composes the
implemented core, ontology, provenance, context, evidence, graph, storage,
retrieval, and symbolic reasoning contracts. Use lower-level packages directly
when your research object is a model/theory, novelty prior, validation
procedure, reputation signal, AI proposal, API boundary, security control,
economic record, or governance decision.

ResearchClaim is a facade-owned composition record because the bounded
lower-level modules share IdKind.CLAIM but intentionally do not own one global
claim-content class. It does not redefine those modules' canonical types.

## A defensible claim workflow

1. State bounded subject–predicate–object content.
2. Add applicability dimensions such as population, time, place, jurisdiction,
   frame, scale, procedure, and approximation regime.
3. Define terms whose meaning affects comparison. Missing definitions produce
   under-specification instead of guessed equivalence.
4. Record observations separately from their interpretation as evidence.
5. Declare evidence direction only when the recording source does so; None is a
   valid unknown.
6. Link copied evidence with copies so correlated reports remain visible.
7. Link derived claims to exact dependency revisions.
8. Run a named, bounded method and preserve its result and limitations.
9. Treat revision as history, not overwrite.

The complete path is executable in
[examples/01_quickstart.py](../examples/01_quickstart.py) and
[examples/06_inspect_provenance.py](../examples/06_inspect_provenance.py).

## Part IV — Core workflow recipes

### Submit a claim

**Goal/input:** record bounded content and an optional stable local ID.

~~~python
claim = ceg.submit_claim(
    subject="Earth", predicate="orbits", object="Sun",
    claim_id="earth-orbits-sun",
    provenance_note="transcribed from study protocol",
)
print(claim)
~~~

**Expected:** a CLAIM identity at Version(1) with a provenance activity.
**Interpretation:** submission records an assertion; it does not accept it as
fact. **Common mistake:** reusing an ID raises an actionable input error; revise
the existing claim rather than overwriting it.

### Define context

**Goal/input:** state where an assertion applies and define comparison-critical
terms.

~~~python
claim = ceg.add_context(
    claim,
    {"reference frame": "heliocentric", "time": "J2000 epoch"},
    definitions={
        "reference frame": "Coordinate system used to describe motion.",
        "time": "Temporal reference for the reported coordinates.",
    },
)
~~~

**Expected:** a new claim revision containing a canonical Context and
ontology-backed dimensions. **Interpretation:** a later mismatch is an
applicability difference, not automatically contradiction. **Common mistake:**
omitting definitions on differing axes makes comparison abstain.

### Attach evidence

**Goal/input:** preserve source, observation, declared bearing, and copy
dependence.

~~~python
original = ceg.add_evidence(
    claim,
    source="synthetic:observation-table",
    observation="The measured positions matched the scoped prediction.",
    direction="support",
)
copy = ceg.add_evidence(
    claim.id,
    source="synthetic:secondary-summary",
    observation="The summary repeats the same measurement table.",
    direction="support",
    copies=original,
)
~~~

**Expected:** two EvidenceBundle values; the second SourceLink pins the first
evidence ID and version. **Interpretation:** both directions are declarations,
and the copy is not independent corroboration. **Common mistake:** passing the
now-stale claim object to the second call; use claim.id or get_claim().

### Compare two claims

**Goal/input:** inspect content, dependency, and context without assuming a
general semantic classifier.

~~~python
left = ceg.get_claim("newtonian-macro")
right = ceg.get_claim("newtonian-duplicate")
same_words = left.statement == right.statement
context_relation = ceg.compare_claim_contexts(left, right).relation
print(same_words, context_relation)
~~~

**Expected:** the teaching duplicate has equal content and COMPATIBLE context.
**Interpretation:** exact content/context equality is a reproducible duplicate
baseline. **Common mistake:** calling lexical retrieval a paraphrase detector;
the current API does not classify paraphrase or semantic equivalence.

Derived claims expose exact ClaimRef values through claim.dependencies. To find
dependents, inspect graph edges whose target node represents the selected claim.

### Inspect a contradiction

**Goal/input:** distinguish an opposite assertion from a context mismatch, then
test an explicit logical target.

~~~python
positive = dataset.claim("universal-exactness")
negative = dataset.claim("not-universal-exactness")
print(ceg.compare_claim_contexts(positive, negative).relation)
result = ceg.reason(
    positive,
    target="universally_exact",
    facts=("not universally_exact",),
    rules=(),
)
print(result.status)
~~~

**Expected:** contexts are COMPATIBLE while reasoning returns contradicted for
the stated target. **Interpretation:** contradiction requires a shared scope
and explicit polarity; wording alone is not parsed into logic. **Common
mistake:** treating CONTEXT_MISMATCH as contradiction.

### Inspect provenance and history

**Goal/input:** explain who/what operation produced the current revision and
retain the earlier states.

~~~python
latest = ceg.get_claim(claim.id)
print(*ceg.claim_history(latest), sep="\n")
print(ceg.provenance_of(latest).explain())
~~~

**Expected:** oldest-to-newest revisions and an operation-anchor path ending at
the named session root. **Interpretation:** the trail explains record lineage,
not source credibility. **Common mistake:** expecting mutation in place.

### Ask why, what supports, and what weakens

**Goal/input:** obtain a deterministic structured summary.

~~~python
analysis = ceg.analyze(claim)
print(analysis.explain())
print(analysis.supporting_evidence)
print(analysis.weakening_evidence)
print(analysis.claim.context)
print(analysis.claim.dependencies)
~~~

**Expected:** explicit status, context, evidence partitions, dependencies,
provenance reference, reasoning result when present, and limitations.
**Interpretation:** this answers what was recorded and which method ran, not
why reality must conform. **Common mistake:** using evidence count as
confidence.

### Query reasoning

**Goal/input:** test a target under explicit facts and bounded Horn rules.

~~~python
result = ceg.reason(
    claim,
    target="applicable",
    facts=("macroscopic", "low_velocity"),
    rules=(("scope", ("macroscopic", "low_velocity"), "applicable"),),
    max_steps=256,
)
print(result.status, result.method, result.uncertainty)
~~~

**Expected:** ENTAILED for this input and CONDITIONAL in claim analysis.
**Interpretation:** change a premise or rule and the result may change.
**Common mistake:** supplying natural-language paragraphs as logical literals.

### Retrieve related knowledge

**Goal/input:** recall graph nodes whose labels overlap query tokens.

~~~python
search = ceg.query("Newtonian mechanics low velocity", max_results=5)
print(search.explain())
print(search.ranking.graph_version, search.ranking.query_version)
~~~

**Expected:** ordered candidates, exact revisions, terms, and lexical scores.
**Interpretation:** the ranking is candidate recall. **Common mistake:** treating
no match as proof of absence or score as probability.

### Work with models and theories

**Goal/input:** represent assumptions, predictions, principles, and a validity
domain without turning the model lifecycle into claim truth.

~~~python
from core import Id, IdKind, ProvenanceRef, Version
from models import Assumption, Theory

provenance = ProvenanceRef(Id(IdKind.PROVENANCE, "modeling-activity"))
assumption = Assumption(
    id=Id(IdKind.ASSUMPTION, "low-speed"),
    version=Version(1),
    provenance=provenance,
    text="Velocities are much lower than light speed.",
)
theory = Theory(
    id=Id(IdKind.MODEL, "classical-theory"),
    version=Version(1),
    provenance=provenance,
    assumptions=(assumption,),
    parameters=("mass", "force"),
    predictions=(),
    principles=("classical equation of motion",),
)
print(theory.status, theory.assumptions)
~~~

**Expected:** an immutable proposed Theory with an explicit premise.
**Interpretation:** PROPOSED is a model lifecycle state, not a truth label.
**Common mistake:** storing only a context ID; predictions/validity domains
preserve complete Context revisions.

## Part V — Understanding results

Keep four separations explicit in reports: confidence is not truth; consensus
is not truth; a credential is not correctness; retrieval similarity is not
semantic equivalence. CEG records the inputs needed to study those relations
without hard-coding them as shortcuts.

### Claim analysis states

| State | Safe interpretation |
|---|---|
| UNDERSPECIFIED | The claim has no structured context |
| UNVERIFIED | Context exists, but this session has no reasoning result |
| CONDITIONAL | The explicit target was entailed under supplied facts, rules, context, and method |
| CONTESTED | The supplied symbolic theory contradicted the target or derived both polarities |
| UNKNOWN | The bounded method abstained or could not settle the target |

ESTABLISHED and APPROXIMATE are reserved vocabulary in the facade; the current
automatic analysis does not emit them because doing so requires a domain
validation or model-approximation policy that the facade cannot assume.

Evidence counts do not drive these states. A hundred copied supporting reports
remain recorded declarations, not proof.

### Context comparison

- COMPATIBLE means shared dimensions agree under the exact comparator.
- REFINEMENT means one context adds narrower dimensions.
- CONTEXT_MISMATCH means an interpretable shared axis differs.
- UNDERSPECIFIED means the comparator abstained because dimensions or needed
  definitions are absent.

A context mismatch is never automatically a logical contradiction. See
[examples/05_compare_contexts.py](../examples/05_compare_contexts.py).

### Retrieval

The workbench exposes the repository's lexical baseline. Candidate versions,
matched terms, score, graph revision, query revision, activity, and provenance
remain accessible through SearchResult.ranking. Its score is useful for recall
experiments, not for truth, confidence, novelty, or entailment.

### Symbolic reasoning

CEG.reason() accepts an explicit target, facts, and Horn rules. Prefix a literal
with "not " for negation. The method is deterministic and bounded by max_steps;
it is not natural-language inference. The result is session-local in the
facade, while its input claim and contexts remain durable. For durable,
multi-method reasoning composition, use the lower-level reasoning package and
storage adapter directly.

### Version and provenance discipline

- ClaimRef always pins both identity and Version.
- add_context, add_evidence, and link_claims append revisions.
- claim_history returns oldest to newest.
- provenance_of walks the operation anchor to the named workbench root.
- SQLite records use an explicit allowlisted codec; persisted bytes cannot name
  arbitrary import paths.

When reopening a database, use the same provenance_label used to create it.
Different labels intentionally create a separate provenance root.

### Working with the fixture corpus

~~~python
from pathlib import Path
from ceg import CEG

with CEG() as ceg:
    dataset = ceg.load_dataset(Path("examples/data/contextual_mechanics.json"))
    claim = dataset.claim("epistemic-revision")
    print(dataset.explain())
    print(*ceg.claim_history(claim), sep="\n")
~~~

The loader validates metadata, bounds, handles, directions, dependency order,
and copied-source order. It is designed for small fixtures (at most 2 MB and
1,000 claims), not bulk ingestion. Dataset metadata records ID, version,
license, and description so experiment output can name the exact corpus.

## Part VI — Reproducible experiments

Record:

- hypothesis and non-goals;
- dataset identity, version, license, and selection method;
- exact CEG and Python revision/environment;
- method labels, parameters, and deterministic seed where relevant;
- evaluation metric, baseline, uncertainty/confidence method;
- abstentions separately from software failures;
- source-dependence handling;
- results plus negative and failure analysis;
- known semantic limitations and external-validity limits.

Use this conventional layout:

~~~text
research/
└── experiments/
    └── my_experiment/
        ├── README.md
        ├── config.yaml
        ├── run.py
        ├── results/
        └── tests/
~~~

README.md states the hypothesis and non-goals. config.yaml pins dataset,
method, baseline, parameters, and seed. run.py emits machine-readable results;
tests check fixture/method contracts. Keep generated results separate from
production code and record the environment needed to reproduce them.

[examples/07_run_research_experiment.py](../examples/07_run_research_experiment.py)
shows a minimal structural run. It emits JSON and can save it with --output.
Those counts validate corpus structure only; they do not validate scientific
claims.

## Part VII — Adding a research dataset

The small workbench fixture format has metadata, optional entities, and ordered
claims. Each claim requires a unique handle plus subject, predicate, and
object. Context contains dimensions and optional definitions. Evidence contains
a unique handle, source, observation, optional direction, and optional copies
handle. depends_on lists earlier claim handles.

Start by copying examples/data/contextual_mechanics.json, replace its synthetic
records, and preserve:

- stable dataset ID and semantic version;
- SPDX-compatible license identifier and source rights;
- provenance notes sufficient to locate origin and transformation;
- definitions for comparison-critical context axes;
- copied/derived source links;
- deterministic order and no forward handles;
- a test that loads it and checks intended edge cases.

Do not put private, restricted, executable, or unreviewed third-party content
into a public fixture. The loader is bounded for local research and not a
malware scanner or privacy review.

## Part VIII — Benchmarking

The benchmarks/ directory contains shared fixtures/evaluators; module-local
benchmarks record methods and limitations. Add a research method beside its
owning module, keep the existing baseline unchanged, then compare both on the
same versioned fixture. Report coverage/abstention as well as accuracy, and use
a confidence interval when making a performance or quality claim.

A benchmark smoke run checks contract wiring only. Do not report it as
production latency, semantic accuracy, calibration, or external validity unless
the benchmark was designed and powered for that claim. See the module
BENCHMARK_REPORT.md files for concrete commands and failure analyses.

### Existing specialist benchmark paths

- Context false-conflict work: context.compare_contexts and the versioned
  context benchmark corpus.
- Model applicability: models.assess_approximation with exact model/context
  revisions.
- Prior-aware novelty: retrieval.retrieve → novelty.select_priors →
  novelty.assess_selected_novelty; never manually discard the selection
  envelope.
- Human review: the validation state machine; its outcomes are procedural.
- Reputation: independently resolved outcomes are required for reliability;
  procedural alignment alone must abstain.
- AI: citation-gated proposal records that always require independent review.
- Economics/governance: no-transfer accounting and manual ratification only.

Each package's AGENTS.md, IMPLEMENTATION_REPORT.md, and BENCHMARK_REPORT.md
state its invariants and measured limitations.

## Part IX — Common research extensions

| Extension | Owning location | Boundary to preserve |
|---|---|---|
| Context comparison strategy | ceg/context | Return typed mismatch/refinement/underspecification; keep activity provenance |
| Evidence-quality model | research first, then ceg/evidence if graduated | Source dependence and declared bearing are not truth |
| Retrieval method | ceg/retrieval | Produce candidates/ranking only; no epistemic judgment |
| Novelty algorithm | ceg/novelty | Consume version-pinned selected priors and preserve coverage |
| Probabilistic reasoner | ceg/reasoning/probabilistic | Explicit assumptions, method, context, uncertainty, and bounds |

Begin experimental work under research/. Graduate it only with reproducibility,
license/security review, stable interfaces, tests, benchmark evidence, docs,
and an ADR when architecture changes.

## Part X — Troubleshooting

| Symptom | Diagnosis | Action |
|---|---|---|
| Missing context error | Comparison/reasoning requires applicability | add_context with explicit values/definitions |
| Missing provenance error | A lower-level object lacks ProvenanceRef | create a distinct activity/anchor and pass its reference |
| Duplicate ID | Immutable first version already exists | query history; choose a new identity or append the supported revision |
| Database initialization/reopen failure | path, codec, schema, or root mismatch | verify path and codec version; inspect before migration |
| Invalid evidence | observation/source/claim kind or exact version is inconsistent | preserve the canonical Observation and SourceLink values |
| Unknown relation/direction | unsupported string was supplied | use the owning enum; leave direction None when unstated |
| Fixture error | required field, bound, duplicate, or forward handle failed | fix the JSON location named in DatasetFormatError |
| Retrieval returns nothing | no graph label shares a normalized term | inspect labels/tokens; treat empty recall as abstention |
| Reasoning returns UNKNOWN | bounded explicit theory did not settle target | inspect target, facts, rules, context, limits, and uncertainty |

For a full debugging record, print claim, claim.context, claim.evidence,
claim.dependencies, provenance_of(claim), claim_history(claim), the reasoning
result, and the storage database path. Do not bypass an unknown result merely
to obtain a binary answer.

## Current limitations

The facade has no general natural-language claim parser, semantic vector index,
automatic context completion, automatic truth aggregation, or production auth.
It does not yet wrap every specialist workflow. These omissions are explicit
because guessing would erase uncertainty or cross module ownership boundaries.
See the [UX audit](USER_EXPERIENCE_AUDIT.md) and
[open problems](OPEN_PROBLEMS.md).
