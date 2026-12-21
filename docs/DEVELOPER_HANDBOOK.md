# Developer Handbook

This guide is for application developers and contributors. Read the root
AGENTS.md, then the AGENTS.md in every module you change. Those files define
scope and dependency rules; accepted ADRs define cross-module contracts.

## Environment

For examples or application prototyping:

~~~bash
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python examples/02_build_graph.py
~~~

For a new contributor environment:

~~~bash
python3 scripts/bootstrap.py --venv .venv --dev
~~~

The --dev option installs the pinned versions in requirements-dev.txt. The
repository-wide gate can use this environment for every module.

~~~bash
CEG_PYTHON="$PWD/.venv/bin/python" sh scripts/verify_core_ontology.sh
~~~

For a focused facade loop, run this from an environment prepared by the
bootstrap:

~~~bash
.venv/bin/python -m pytest tests/ux
~~~

## Repository tour

| Path | Purpose |
|---|---|
| ceg/ | Independently owned domain packages plus the application-edge CEG facade |
| tests/ | Cross-module contracts, benchmark fixture checks, and UX journeys |
| docs/ | Design, ADRs, handbooks, operations, audits, and research references |
| examples/ | Small executable public-API journeys and sample data |
| benchmarks/ | Shared benchmark fixtures/evaluators; module benchmarks stay with owners |
| research/ | Hypotheses, exploratory methods, results, and negative findings |
| scripts/ | Offline checkout bootstrap and authoritative verification |

Do not place production imports from research notebooks into a domain module.
Do not treat an implementation report as current without checking source/tests.

## Dependency model

The module map is normative. In broad terms:

~~~text
core
├── ontology ── context ── models
├── provenance
├── evidence
├── graph ── retrieval ── novelty
└── storage

reasoning composes typed graph/context/evidence/model inputs
validation/reputation/ai/security/economics/governance own bounded workflows
api owns transport-neutral DTO and operation contracts
ceg.CEG composes public APIs at the application edge
~~~

The diagram omits several allowed lateral dependencies; use
[MODULE_MAP.md](MODULE_MAP.md) for exact ownership. Never solve an import cycle
with a duplicate domain class. Put shared identity/version/error vocabulary in
core, keep domain values in their owner, and consume them through public
interfaces.

## Canonical domain ownership

| Concept | Canonical owner | Notes |
|---|---|---|
| Id, Version, errors, EpistemicState | core | shared vocabulary; never duplicate in another module |
| Entity/activity/derivation/anchor | provenance | exact revision references and append-only lineage |
| Claim identity | core IdKind.CLAIM | no universal lower-level claim-content class; ceg.ResearchClaim is application composition |
| Term, Class, Property, Shape | ontology | context dimensions reference canonical Property |
| Context, Dimension, Definition | context | complete immutable values cross model/reasoning boundaries |
| Observation, Evidence, SourceLink | evidence | observation and interpretation have separate provenance |
| Model, Theory, Assumption, Prediction | models | validity and approximation preserve Context/revisions |
| Node, Edge, Graph, Path | graph | structure only; no reasoning or persistence policy |
| Record, Event, Snapshot, codec/adapter ports | storage | durable payload is distinct from domain and API DTO |

Retrieval, novelty, reasoning, validation, reputation, AI, API, security,
economics, and governance own their result/workflow values. Check
MODULE_MAP.md before introducing any cross-domain enum or reference type.

## Public surfaces

### Research workbench

ceg.CEG provides:

- create_entity, submit_claim, add_context, add_evidence, link_claims;
- get_claim, claims, claim_history, graph;
- query, compare_claim_contexts, reason, analyze;
- provenance_of, load_dataset, close, and context-manager use.

Returned objects are not lossy dictionaries. ResearchClaim embeds canonical
Context, Observation, Evidence, SourceLink, and exact ClaimRef values; query
and reasoning return their lower-level typed results.

### Specialist modules

Import specialist functions from their owning top-level package:

~~~python
from context import compare_contexts
from evidence import assess_dependence, assess_evidence
from models import assess_approximation
from retrieval import retrieve
from novelty import assess_selected_novelty, select_priors
from reasoning import compose
~~~

Constructors are intentionally explicit: identity kind, version, provenance,
UTC timestamp, context, and activity are part of the contract. Do not add a
shortcut that invents or drops one of these fields.

### Public versus internal

- Names exported by a package __init__.py and documented in its AGENTS.md are
  the supported module interface.
- Repository Protocol types are extension contracts; adapters should satisfy
  their contract tests.
- Underscore-prefixed names, test builders, benchmark helpers, and facade
  _workbench_codec are internal implementation details.
- research/ methods are experimental until the graduation requirements in
  DEVELOPMENT.md are met.
- Design-document endpoints and future mechanisms are not APIs unless code,
  public exports, and tests exist.

Semantic compatibility still requires reviewing ADRs and versions; a public
name does not permit changing its meaning silently.

## Error model

All foundation and facade errors inherit core.CoreError. Use a specific error
for expected failure modes:

- malformed untrusted input → MalformedInputError or ResearchInputError;
- bounded resource exceeded → ResourceLimitError;
- missing provenance → MissingProvenanceError;
- stale immutable revision → StaleVersionError or StaleClaimRevisionError;
- intentionally unsupported semantics → UnsupportedSemanticsError;
- facade lookup/context/dataset lifecycle → the corresponding ceg error.

Messages at user-facing boundaries must say what was rejected and how to fix
it. Do not catch a typed epistemic abstention and turn it into a software error,
or catch a software error and return UNKNOWN.

## Storage and codecs

The durable adapter is append-only over (Id, Version). Register every nested
dataclass and enum with ExplicitDomainJsonCodec; never deserialize a class name
from persisted data. Codec name, version, and schema fingerprint are part of
compatibility. Use exact/latest queries deliberately, pin derivations, and
apply migrations transactionally with authorization and rollback tests.

The workbench demonstrates this composition in _workbench_codec(). It uses a
least-privilege local principal and keeps operation provenance separate from
the objects being changed. Production applications must supply their own
identity/authentication boundary and backup policy.

## Adding a feature

1. Identify the owning module in MODULE_MAP.md.
2. Read root/local agent instructions, relevant design docs, ADRs, and current
   tests/reports.
3. Write the invariant and expected unknown/abstention behavior first.
4. Reuse canonical types; do not recreate IDs, contexts, provenance, errors, or
   epistemic states.
5. Add unit tests and a cross-module regression test when data crosses a
   boundary.
6. Add adversarial bounds/authorization tests for untrusted input or mutation.
7. Add a benchmark only when making a semantic or performance claim.
8. Update public exports and docs, then run the full gate.

Major dependency or meaning changes require an ADR. A facade convenience method
may compose existing behavior, but it must not silently create a new source of
truth or bypass human validation.

## Adding a relation

1. Decide whether the relation is shared vocabulary or domain-local. Shared
   relation kinds belong in core/ontology; workflow states stay with their
   owner.
2. Specify direction, allowed endpoint identity kinds, exact-version behavior,
   context sensitivity, uncertainty, and unknown semantics.
3. Add the canonical enum/term/value and constructor validation.
4. Update graph or workflow projections without moving semantic judgment into
   graph.
5. Register new nested types/enum values in every durable codec. A fingerprint
   change needs compatibility and migration review.
6. Update API projection, integration tests, docs, and benchmark fixtures.

Never add a second local relation enum because importing the owner feels
inconvenient.

## Adding an epistemic state

An enum edit is not sufficient. Write an ADR or contract-impact note covering:

- formal meaning, transition rules, and how it differs from UNKNOWN;
- which reasoning strategies may emit it and with what explanation;
- serialization/codec fingerprint and stored-history compatibility;
- API DTO representation and client fallback behavior;
- validation/reputation/AI/economic/governance interpretation;
- examples, exhaustive tests, migrations, and documentation.

Do not map a new state to TRUE/FALSE for convenience, and do not silently make
old exhaustive matches choose a default.

## Adding a reasoning strategy

Implement the narrow reasoning strategy Protocol/contract and consume immutable
typed inputs. Keep orchestration in reasoning, not in storage, API, UI, or
economics. The strategy must identify its method/version, use separate activity
provenance, preserve graph/context/model/evidence revisions, bound resources,
and return uncertainty/abstention distinctly from failure.

Add deterministic unit cases, contradictions/both-polarities, missing-context
cases, adversarial bounds, coordinator integration, and a benchmark against an
unchanged baseline. Do not let candidate retrieval decide entailment.

## Adding a storage backend

Implement RepositoryAdapter and TransactionalRepositoryAdapter behavior rather
than importing the backend into domain packages. Reuse the storage contract
tests for append-only histories, exact/latest queries, stale writes,
transactions, rollback, authorization, snapshots, migrations, provenance, and
codec compatibility. Add backend-specific backup/restore, concurrency, failure
injection, and performance tests.

Payload codec and schema version are durable contracts. Never use reflective
pickle-like decoding or discard unknown historical bytes to make a migration
pass.

## Adding retrieval

Retrieval owns index version, candidate recall, ranking, query, activity, and
measured recall behavior. It does not own claim truth, novelty, contradiction,
or evidence quality. A new implementation must preserve exact graph/query
revisions, deterministic tie behavior where claimed, bounded query/index
resources, empty-result abstention, and provenance.

Benchmark Recall@k and failure groups on a versioned licensed corpus. Downstream
novelty must consume the ADR 0021 selection envelope rather than manually
turning candidates into priors.

## Testing and benchmark claims

The full verifier runs unit, integration, static-type, lint, format, dependency,
schema/checksum, and benchmark smoke checks. User documentation is covered by
tests/ux: it executes all seven examples, exercises persistence/errors, and
checks required navigation.

Report benchmark method, fixture version/license/checksum, baseline, metric,
sample/repetition count, environment, uncertainty, abstention coverage, and
failure analysis. A contract-conformance benchmark does not establish semantic
accuracy; a smoke timing does not establish production throughput.

## Security and data handling

- Treat labels, paths, query terms, dataset JSON, and API DTOs as untrusted.
- Bound text, collections, search breadth, reasoning steps, and payload depth.
- Keep authorization decisions at mutation/read boundaries.
- Preserve original source and copy lineage; do not count dependent sources as
  independent.
- Avoid reflective decoding, network calls in examples, or hidden LLM calls.
- Never log secrets or convert credentials/reputation/wealth into truth.
- Pin exact revisions across provenance, derivation, novelty, validation, and
  governance workflows.

Read [SECURITY.md](SECURITY.md) and module threat/control reports before a
deployment.

## Debugging

- Import failure after clone: rerun scripts/bootstrap.py with the same venv.
- Stale claim mutation: call get_claim() and build on the latest revision.
- Context comparison abstains: add the missing dimensions/definitions; do not
  coerce the result.
- Retrieval returns nothing: inspect tokenized terms and graph labels; empty
  recall is valid.
- SQLite reopen fails: verify codec version/schema and provenance roots before
  attempting a migration.
- Full gate differs from a focused run: use the exact command in
  [DEVELOPMENT.md](DEVELOPMENT.md), which defines module paths/environments.

## Release/readiness checklist

- [ ] Correct owning module selected and root/local AGENTS.md followed.
- [ ] No canonical domain type or error taxonomy duplicated.
- [ ] Public contract, dependency direction, and non-goals preserved.
- [ ] Unit, contract, integration, scenario, adversarial, and relevant
  benchmark tests added.
- [ ] Context, provenance, uncertainty, errors, and exact revisions survive
  every changed boundary.
- [ ] Storage migration/rollback/codec compatibility tested when applicable.
- [ ] Public snippets and examples execute without network or secrets.
- [ ] Documentation states implemented behavior and known limitations.
- [ ] Full verifier passes and no generated caches/databases are newly
  committed.
- [ ] Review finds no epistemic overclaim.
