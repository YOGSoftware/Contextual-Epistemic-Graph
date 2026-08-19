# CEG Completed-Module Integration Audit

Date: 2026-08-16

## Overall status

**PASS_WITH_ISSUES.** All nine implemented module boundaries pass their unit,
type, lint, format, import-order, cross-module integration, and shared benchmark
contract gates after the small coverage and documentation repairs recorded
below. No confirmed implementation defect requires a substantial follow-up.
The remaining issues are limitations of the small curated benchmark corpus and
bounded baselines, not failed contracts.

| Module | Status | Readiness | Verified basis |
|---|---|---|---|
| `core` | PASS | READY | Canonical IDs, versions, epistemic values, provenance anchors, and typed failures; no upstream dependency; 68 tests |
| `ontology` | PASS | READY | Versioned vocabulary, canonical property constraints, identified validation subjects/activities, context retention, and structured violations; core only; 74 tests |
| `provenance` | PASS | READY | Immutable revision histories, exact/latest/history queries, stale/tamper policy, resolvable anchors, and version-pinned derivations; core only; 57 tests |
| `context` | PASS | READY | Complete ontology-backed dimensions and deterministic comparison preserve exact vocabulary/context revisions; 12-case benchmark and false-conflict sentinel; 64 tests |
| `evidence` | PASS | READY | Observation/evidence revisions, exact copy links, bearing, dependence, provenance, and abstention are preserved; 8-case benchmark; 77 tests |
| `models` | PASS | READY | First-class assumptions, complete contexts, ontology terms, exact approximation targets, and revision history are preserved; 5-case benchmark; 48 tests |
| `graph` | PASS | READY | Typed structure, exact entity/derivation revisions, traversal, and reproducible projection integrate with ontology/reasoning; 6-case benchmark; 112 tests |
| `storage` | PASS | READY | Immutable records/events/blobs, exact snapshots, SQLite transactions/rollback, authorization, migration provenance, codec compatibility, and benchmark; 51 tests |
| `reasoning` | PASS | READY | Bounded symbolic, probabilistic, argumentation, and lossless coordination contracts preserve exact upstream revisions, context, provenance, abstention, and distinct epistemic meanings; 41 tests |

## Contract and dependency audit

The verified production dependency graph is acyclic. `core` is the shared value
root. `ontology` and `provenance` import only `core`; `context` imports `core`
and `ontology`; `models` imports `core`, `ontology`, and `context`; `graph`
imports `core` and `ontology`; `evidence` currently imports only `core`, which
is an allowed subset of its declared upstream set. `storage` imports only
`core` plus the standard library.

Reasoning remains decomposed: `symbolic` consumes core/graph/context/models,
`probabilistic` consumes core/context/evidence/models, `argumentation` consumes
core/context, and the coordinator consumes the three sibling result contracts
plus core/context. Unused declared upstream dependencies are not reverse
dependencies. AST scans found no downstream, economics, governance, API,
storage, research, notebook, or simulation imports. Fresh-process imports in
both forward and reverse module order passed, providing an additional circular-
import smoke check.

Module-local audit envelopes, activity records, and `Uncertainty` notes share
structure intentionally but remain owned semantic types; no module presents
them as interchangeable canonical values. Cross-module identity, revision,
provenance, errors, relations, and general epistemic-state types come from
`core`. Vocabulary comes from `ontology`, applicability from `context`, and
method-specific outcomes remain distinct in `reasoning` rather than being
collapsed into a duplicate universal truth/confidence type.

## Boundary preservation verified

- **Identity and revisions:** canonical `IdKind` checks cover vocabulary,
  subjects, activities, results, lineage, graph structures, storage records,
  and reasoning inputs/results. Provenance derivations, graph references,
  evidence observations/copies, model approximations, storage snapshots, and
  all reasoning methods pin exact versions.
- **Context and vocabulary:** validation results retain the subject context;
  context dimensions carry complete ontology `Property` records; definitions
  and assumptions carry ontology `Term` records; models and all reasoning
  results retain complete immutable `Context` values. Equal labels never
  silently establish canonical vocabulary identity.
- **Provenance:** every record/result requires a `ProvenanceRef`; lineage stores
  resolve stable anchors and retain exact history. Derivation references pin
  exact entity/activity revisions. Each validation, comparison, graph,
  assessment, reasoning, migration, and composition activity has its own audit
  identity/envelope and is checked for prohibited provenance reuse.
- **Errors and abstention:** malformed, missing-provenance, ambiguous, stale,
  adversarial, unsupported-codec, authorization, and resource-limit paths stay
  typed. `UNKNOWN`, `UNDERSPECIFIED`, `BOTH`, `PARTIAL`, unresolved states,
  absent lookups, and empty bounded results remain explicit outcomes rather
  than being coerced to false or success.
- **Epistemic separation:** shape validity, context compatibility, evidence
  bearing/dependence, model declarations, graph reachability, symbolic
  entailment, probability, and Dung acceptability retain distinct meanings.
  The coordinator preserves original payloads and reports only completeness;
  it does not vote, average, or synthesize truth.
- **Persistence:** in-memory storage accepts complete deeply immutable domain
  payloads and enforces envelope equality. Durable SQLite uses safe explicit
  codecs and exact structural manifests rather than reflective reconstruction;
  exact snapshot membership cannot drift when later revisions arrive.

## Integration problems found and fixes applied

1. **Reasoning was absent from the repository verification command.** Added the
   reasoning pytest, mypy, Ruff lint, and Ruff format gates to
   `scripts/verify_core_ontology.sh`, with the documented upstream/sibling
   import paths.
2. **The repository integration suite stopped at storage.** Added a ninth-module
   regression that creates an ontology-backed context, graph and model inputs,
   exact evidence/dependence records, then runs symbolic, probabilistic, and
   argumentation reasoning. It verifies lossless composition of one claim
   revision/context and an immutable storage round-trip of the composite.
3. **Evidence's implementation report claimed dependency enforcement without a
   test file.** Added an AST dependency test covering both declared-upstream and
   forbidden downstream/storage imports.
4. **Verification documentation and implementation reports were stale.**
   Updated the development guide, module counts, completed-consumer language,
   and nine-module integration references to the verified 605-test gate.
5. **Four completed modules lacked a shared executable benchmark contract.**
   Added ADR 0017, checksum-pinned/versioned CC0 fixtures, immutable schema and
   manifest loading, public-interface evaluators, golden/preservation tests,
   reproducible performance reporting, and module benchmark reports. Context
   additionally reports naïve downstream false-conflict risk separately from
   correct ADR 0008 relation conformance.

No domain algorithm or production dependency direction was redesigned. The
benchmark contract is external tooling; production modules never import it.
The context, evidence, models, and graph benchmark follow-ups are marked
resolved, while their reports explicitly retain corpus and semantic limits.

## Tests and checks executed

Primary repository gate:

```text
sh scripts/verify_core_ontology.sh
git diff --check
```

Final gate results:

- core: **68 passed**; mypy and Ruff lint/format passed;
- ontology: **74 passed**; mypy and Ruff lint/format passed;
- provenance: **57 passed**; mypy and Ruff lint/format passed;
- context: **64 passed**; mypy and Ruff lint/format passed;
- evidence: **77 passed**; mypy and Ruff lint/format passed;
- models: **48 passed**; mypy and Ruff lint/format passed;
- graph: **112 passed**; mypy and Ruff lint/format passed;
- storage: **51 passed**; mypy and Ruff lint/format passed;
- reasoning: **41 passed**; mypy and Ruff lint/format passed;
- nine-module integration: **6 passed**;
- shared fixture contract/golden preservation suite: **7 passed**;
- root mypy and Ruff lint/format: passed.

Total executed by the repository gate: **605 passing tests**. The models mypy
run emits one informational note about unchecked bodies of untyped test
functions and reports no error. Forward- and reverse-order fresh-process import
smoke checks both passed.

Benchmark harnesses were also rerun with their fixed published seeds:

- storage synthetic v1, 500 operations × 9: SQLite batched append median
  **7.910 ms** (95% bootstrap interval 7.827–8.047), exact reads median
  **10.035 ms** (9.901–10.306), median file size **274,432 bytes**;
- reasoning synthetic v1, 500 cases × 9: expected-case accuracy **1.0** for all
  four workloads; medians were symbolic **18.190 ms**, probabilistic
  **11.218 ms**, argumentation **27.102 ms**, and coordination **11.479 ms**.
- shared fixture v1, 500 cases × 9: all **31/31** context, evidence, models, and
  graph outcomes matched with zero preservation failures. Context's separate
  misuse sentinel flagged **3/7** non-conflicting scoped pairs (reference frame,
  jurisdiction, and time) that a naïve consumer could wrongly translate from
  `CONTEXT_MISMATCH` into claim contradiction.

These reruns are consistent with the committed benchmark reports and remain
local structural microbenchmarks, not scientific-validity evidence or service
SLOs.

## Remaining risks

- The shared 31-case corpus is curated structural conformance evidence, not a
  representative population sample or empirical scientific-validity dataset.
- Context's 3/7 false-conflict sentinel shows that downstream consumers need an
  explicit claim-compatibility policy; it is not a failure of context relation
  classification and does not justify erasing distinct scopes.
- Ontology implements a bounded SHACL-flavoured subset. Context comparison is
  exact-value baseline semantics. Evidence/model baselines mirror declarations
  and do not infer scientific adequacy or truth.
- `graph.Path` cannot independently prove edge connectivity without a `Graph`;
  the producing traversal verifies it. Reasoning is deliberately limited to
  propositional Horn inference, binary independent-evidence Bayes, grounded
  Dung semantics, and lossless composition.
- Most non-ID external text is bounded but does not uniformly reject Unicode
  control/format characters. Older module envelopes accept caller-supplied
  naive datetimes while storage and reasoning require timezone-aware UTC.
- `core.ProvenanceRef` identifies a stable anchor, not an exact anchor revision;
  exact lineage history is available through provenance queries. Changing the
  shared reference shape would require a separate ADR and migration.
- SQLite is a bounded single-node adapter. Backup/restore drills, retention,
  encryption-at-rest, replication, network concurrency, online migrations, and
  broader application codecs remain deployment work.
- The closed `IdKind` taxonomy requires an ADR-backed migration when another
  stable record category is introduced.

## Recommended next repair task

Extend ADR 0017 with an independently annotated, representative domain corpus
and a downstream claim-compatibility benchmark for temporal, jurisdictional,
and reference-frame scope. Keep context relation conformance separate from the
consumer policy, and require version/checksum/provenance preservation before
considering any production semantic change.
