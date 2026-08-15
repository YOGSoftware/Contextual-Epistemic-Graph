# CEG Completed-Module Integration Audit

Date: 2026-08-15

## Overall status

**PASS_WITH_ISSUES.** All six completed-module test/type/lint/format gates pass,
and the cross-module contract preserves canonical identity, input revisions,
context vocabulary, provenance anchors, uncertainty/abstention, and typed
errors through the implemented boundaries. The substantial provenance
revision-contract defect found by this audit is resolved by ADR 0012; remaining
issues are staged benchmark and bounded-baseline risks.

| Module | Audit status | Readiness | Basis |
|---|---|---|---|
| `core` | PASS | READY | Canonical identity/version/error/epistemic values; no dependencies; 68 tests |
| `ontology` | PASS | READY | Validation envelope and ID-kind defects repaired; deterministic bounded baseline; 74 tests |
| `provenance` | PASS | READY | Immutable revision histories, explicit exact/latest/history queries, typed stale policy, and pinned derivations; 57 tests |
| `context` | PARTIAL | READY | Implemented comparator/integration pass; research benchmark remains staged; 64 tests |
| `evidence` | PARTIAL | READY | Observation/copy/assessment revisions now preserved; benchmark/golden fixtures remain staged; 75 tests |
| `models` | PARTIAL | READY | Context/vocabulary/approximation revisions preserved; benchmark remains staged; 48 tests |

`PARTIAL` for context/evidence/models denotes a documented research benchmark
gap, not a confirmed implementation defect in the bounded deterministic
baseline. No audited module remains `NEEDS_FIX` after the provenance repair.

## Contracts and dependency direction

The production dependency graph is unidirectional and cycle-free:

```text
core -> ontology -> context -> models
  |          |          ^
  |          +--------> models
  +-> provenance
  +-> evidence
```

- `core` imports no downstream package.
- `ontology` and `provenance` import only `core`.
- `context` imports `core` and `ontology`.
- `evidence` currently imports only `core`, an allowed subset of its declared
  `core`/`ontology`/`provenance` upstream edges. Integration resolves its core
  `ProvenanceRef` values through the provenance store without reversing the
  production dependency.
- `models` imports only `core`, `ontology`, and `context`.
- Dependency-scan tests pass; there are no imports from downstream reasoning,
  validation, economics, governance, storage, API, notebooks, or research.

## Boundary preservation verified

- **Identity:** canonical ontology, context, evidence, observation, assumption,
  model, provenance, activity, derivation, and result `IdKind` values are
  enforced at constructors.
- **Versions:** ontology validation now exposes both shape and subject versions;
  context comparison exposes both context versions; evidence records pin the
  observation revision, copy edges pin copied evidence revisions, and evidence
  results expose assessed revisions; model approximation pins and exposes both
  model revisions. Derived IDs bind activity revisions as well as input
  revisions. Provenance retains every `(Id, Version)` revision, exposes exact
  and latest queries separately, rejects stale appends, and pins derivation
  entity/activity targets to exact revisions.
- **Context/vocabulary:** context dimensions embed versioned/provenance-bearing
  ontology `Property` records; definitions and model assumptions embed ontology
  `Term` records; predictions and validity domains preserve complete `Context`
  records through model assessment.
- **Provenance:** every record/result carries a core `ProvenanceRef`; integration
  tests resolve those refs through `ProvenanceAnchor` records. Assessment and
  comparison activities carry their own provenance, method, version, and time.
- **Errors and abstention:** malformed kinds/shapes, missing provenance,
  unsupported semantics, resource limits, stale versions, and tampering use
  typed core errors. Ontology `UNKNOWN`, context/evidence/models
  `UNDERSPECIFIED`, evidence `UNKNOWN`, absent store lookups, and core unresolved
  epistemic states remain valid abstentions rather than truth guesses.
- **Epistemic separation:** evidence bearing, dependence, context compatibility,
  model approximation, confidence/probability, lifecycle state, and validation
  outcome remain distinct from universal truth.

## Integration problems and fixes applied

1. **Ontology validation omitted the shape revision and accepted malformed
   result categories.** Added `shape_version`, canonical kind checks for
   subject/context/shape/activity/violations, method/output bounds, coherent
   outcome/violation validation, activity provenance separation from both
   inputs, and digest identity over activity/shape/subject revisions.
2. **Context result IDs ignored activity revisions and public results permitted
   contradictory relation details.** Bound activity version into result IDs and
   enforced refinement/mismatch coherence.
3. **Evidence hashed but did not expose assessed input revisions.** Added
   `evidence_version` and aligned `item_versions`, and bound activity versions
   into both assessment result IDs.
4. **Evidence lost revisions before assessment.** Added
   `Evidence.observation_version` and `SourceLink.copies_version` so observation
   interpretations and copy edges identify exact immutable revisions.
5. **Evidence dependence results permitted contradictory details.** Enforced
   aligned item/version tuples, dependent subsets, and relation/detail
   coherence.
6. **Ontology claimed untrusted text bounds that did not exist.** Added 1 KiB
   bounds for term/class/property/shape labels and definitions and ontology
   uncertainty reasons.
7. **Repository verification omitted two completed modules.** Extended
   `scripts/verify_core_ontology.sh` and `docs/DEVELOPMENT.md` to run all six
   modules and the expanded integration contract.
8. **Documentation drift:** amended ADRs 0006/0008/0010 and affected module
   reports; corrected obsolete provenance ID-kind docstrings.
9. **Provenance conflated stable identity and revision identity.** Added ADR
   0012, immutable monotonic histories for every record category, separate
   exact/latest/history port queries, typed stale-version rejection,
   `EntityRevisionRef`/`ActivityRevisionRef`, exact derivation integrity, and a
   breaking pre-release migration from ID-only queries.

## Tests added or extended

- Ontology: complete input-revision/result-identity binding, canonical context
  and violation kinds, distinct subject/activity provenance, result coherence,
  and vocabulary-text resource limits.
- Context: activity-version result identity and relation/detail coherence.
- Evidence: exposed evidence/item versions, activity-version identity,
  observation/copy revision preservation, copy-version validation, and
  dependence relation/detail coherence.
- Provenance: two-revision append/history, exact/latest lookups across record
  categories, replay/tamper/stale distinctions, exact missing-reference
  rejection, and derivations pinned to non-latest entity/activity revisions.
- Integration: full `core -> ontology/context/provenance/evidence/models`
  construction proving revision, vocabulary, context, and resolvable provenance
  preservation through evidence and model results, plus ontology activity and
  entity revision pinning through the lineage port.

## Verification commands and results

Primary repository gate, run from the repository root:

```text
sh scripts/verify_core_ontology.sh
```

Final results:

- core: **68 passed**; mypy, Ruff lint, and Ruff format passed;
- ontology: **74 passed**; mypy, Ruff lint, and Ruff format passed;
- provenance: **57 passed**; mypy, Ruff lint, and Ruff format passed;
- context: **64 passed**; mypy, Ruff lint, and Ruff format passed;
- evidence: **75 passed**; mypy, Ruff lint, and Ruff format passed;
- models: **48 passed**; mypy, Ruff lint, and Ruff format passed;
- six-module integration: **4 passed**; Ruff lint/format passed.

Total: **390 passing tests** across the runner. `git diff --check` passed after
the provenance documentation update.
Mypy emits one informational note that an untyped models test function body is
not checked by default; it reports no type errors.

## Remaining risks

### Bounded/staged risks

- Context, evidence, models, and provenance do not yet publish the benchmark
  artifacts required by their agent guides. Deterministic baselines are not
  presented as learned or empirically validated classifiers.
- Ontology validation remains a bounded SHACL-flavoured subset; context
  comparison is exact-value baseline semantics; evidence/model assessments
  mirror declarations rather than infer scientific adequacy or truth.
- Module-local `Uncertainty` and activity-envelope types intentionally avoid
  forbidden cross-dependencies but duplicate structure. Generic consumers must
  not assume these distinct domain types are interchangeable.
- Caller-supplied datetimes may be naive; most non-ID text rejects empty and
  overlong content but does not uniformly reject Unicode control/format
  characters.
- Ontology validation carries context as an opaque `CONTEXT` ID because
  ontology cannot depend on downstream context. Resolution/compatibility belongs
  in an integration/application layer.
- Evidence's declared ontology/provenance dependency edges are only partially
  exercised in production code: vocabulary policy is not yet needed by the
  bounded baseline, and provenance resolution occurs in integration/storage.
- The closed core ID taxonomy requires an ADR-backed migration for future
  stable record categories.
- Durable storage adapters must implement ADR 0012's monotonic append and
  exact/latest/history semantics; unordered imports need a future validated
  transactional application/storage operation.
- Core `ProvenanceRef` identifies a stable anchor rather than an exact anchor
  revision. Exact anchor history is available through the lineage port; making
  all provenance references revision-pinned would be a separate cross-module
  migration.

## Recommended next repair task

The provenance repair is complete. Before relying on a durable adapter, make
ADR 0012 the storage adapter's contract suite (including monotonic append,
exact/latest/history queries, stale rejection, and exact derivation targets).
The next module may now proceed without inheriting the former ID-only lineage
ambiguity.
