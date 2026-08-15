# Core and Ontology Integration Audit

Date: 2026-08-14

## Overall result

**PASS_WITH_ISSUES**

The `core` module is ready after a small missing-validation fix. The `ontology`
module's implemented value types and bounded shape validator work and depend on
`core` in the documented direction, but the validation-result contract does not
preserve the identity or provenance of the data being validated. Ontology is
therefore partial and needs a focused contract repair before downstream modules
rely on validation results.

| Module | Audit status | Readiness |
|---|---|---|
| `core` | PASS | READY |
| `ontology` | PARTIAL | NEEDS_FIX |

## Scope and evidence reviewed

Reviewed the root and local `AGENTS.md` files, `docs/MODULE_MAP.md`,
`docs/DEVELOPMENT.md`, both implementation reports, all production and test code
in `ceg/core` and `ceg/ontology`, and the relevant design material in
`docs/CONTEXTUAL_EPISTEMIC_GRAPH.md`, `docs/KNOWLEDGE_GRAPH.md`,
`docs/EXAMPLES.md`, `docs/API.md`, `docs/SECURITY.md`, and
`docs/REFERENCES.md`.

Implementation reports were treated as unverified claims. Test, lint, type, and
format commands were run against the actual source.

## Core audit

### What passed

- Public exports match the implemented stable IDs, versions, epistemic states,
  relation kinds, provenance reference, and typed error hierarchy.
- Types are immutable and use explicit `UNKNOWN`/unresolved states rather than
  converting uncertainty into truth.
- `ProvenanceRef` requires a canonical `core.Id` of kind `PROVENANCE`.
- No downstream, economics, storage, API, research, or notebook import exists.
- Ontology imports the canonical `core` classes; no duplicate `Id`, `Version`,
  `ProvenanceRef`, or core error classes were found.

### Fix applied

`Versioned` previously accepted a non-`datetime` timestamp, unlike
`EpistemicState` and `OntologyObject`. This permitted malformed audit metadata
to cross the core boundary. Runtime validation and a regression test were
added.

Core test lint issues that had been excluded by the implementation report's
production-only Ruff command were also corrected. Production behavior was not
changed by those test cleanups.

### Remaining risks

- `Version` deliberately treats prerelease labels as informational: for
  equality, hashing, and ordering, `1.0.0-alpha` equals `1.0.0`. This is
  documented and tested, but consumers must not assume standard SemVer
  prerelease semantics. Stabilize or rename this contract before using it for
  stale-write or compatibility decisions.
- Datetimes are type-checked but timezone awareness is not enforced.

## Ontology audit

### What passed

- All documented domain objects are publicly exported and immutable.
- Identity, version, provenance, timestamp, uncertainty, and explicit
  PASS/FAIL/UNKNOWN outcome survive the implemented `Shape` to
  `ValidationResult` path.
- Imports follow `core -> ontology`; no circular or forbidden imports were
  found. The dependency scan and the added executable integration contract
  test pass.
- Unknown definitions, unknown mappings, quarantined artifacts, and
  underspecified shapes remain explicit rather than being guessed or deleted.
- Shapes own vocabulary constraints rather than graph edges or persistence.

### Fixes applied

- Rejected `Constraint` instances whose `min_count` exceeds `max_count`.
- Rejected empty/non-string property keys and non-tuple property-value
  containers at the runtime trust boundary. Previously lists, strings, and
  other iterables could be silently interpreted using unintended cardinality
  and datatype behavior.
- Added `test_core_integration.py`, which proves ontology uses the canonical
  core types, preserves its envelope on a validation result, and propagates
  core typed failures across the package boundary.

### Integration problems and remaining risks

1. **Validated-input identity and provenance are not preserved (substantial).**
   `validate_shape` accepts an anonymous mapping, and `ValidationResult` stores
   only the shape ID. It reuses the shape's provenance and timestamp. Its
   result ID depends only on shape ID and PASS/FAIL/UNKNOWN outcome. Consequently
   distinct datasets validated against the same shape can produce the same
   result identity and audit envelope. The result cannot answer which data was
   checked, when it was checked, or which activity produced the assessment.
   This conflicts with the repository invariant that every derived state names
   its inputs, method, version, provenance, and time. See
   `ceg/ontology/FIX_REPORT.md`.

2. **Property identity is narrowed to raw strings (substantial).** The public
   validator uses `Mapping[str, tuple[object, ...]]` and looks up each canonical
   `Constraint.property: Id` by `.value`. This discards `Id.kind` and can collide
   if two IDs of different kinds share a value. A repaired input contract should
   use canonical property IDs or a versioned graph/data reference. This is part
   of the same follow-up contract repair.

3. **Context is not explicit.** The local ontology invariant says context must
   be preserved, but ontology objects and validation results contain no context
   reference. The follow-up must decide whether vocabulary artifacts are
   context-independent by definition or add an optional canonical context
   reference; this should be documented before downstream adoption.

4. **Vocabulary identity is weakly typed.** `Term`, `Class`, `Property`,
   `Shape`, `Mapping`, and `ValidationResult` all commonly use `IdKind.ENTITY`;
   `Constraint.property` accepts any `IdKind`. Python class type distinguishes
   records in memory, but their IDs do not enforce the semantic category across
   serialization boundaries.

5. **Lifecycle enums are duplicated.** `TermStatus`, `ClassStatus`,
   `PropertyStatus`, and `ShapeStatus` repeat identical values. They are
   currently consistent, but separate enum types make generic vocabulary
   handling difficult and create drift risk. `MappingStatus` differs
   legitimately. Consolidation would be a design change and was not attempted.

6. **Resource limits are absent.** Labels, definitions, uncertainty reasons,
   shape constraint counts, supplied property counts, and violation output are
   unbounded despite resource-limit failures being named by the module guide.
   This matters before accepting network-originated data.

7. **Validation violations are strings.** A typed `ValidationResult` contains
   free-form violation messages rather than structured constraint/property/error
   records. Downstream code should not parse these strings.

8. **Packaging is module-local.** The documented module commands pass, but a
   combined repository-root pytest invocation does not load the ontology
   package because path configuration lives in each module's `pyproject.toml`.
   No repository-level runner or workspace configuration is currently defined.

9. **The audited implementation is untracked.** `git status --short` reports
   both module implementations, tests, implementation reports, and the new
   audit artifacts as untracked. No commit or staging operation was requested,
   so none was performed. These files must be deliberately reviewed and added
   to version control before a release or handoff can rely on them.

## Tests and checks executed

Final successful commands:

```text
cd ceg/core
.venv/bin/python -m pytest -p no:cacheprovider
.venv/bin/python -m mypy --cache-dir=/tmp/ceg-core-mypy-final core/
.venv/bin/python -m ruff check --no-cache core/ tests/
.venv/bin/python -m ruff format --check --no-cache core/ tests/
```

Results: **68 passed**; mypy clean in 7 source files; Ruff check passed; 12
files formatted.

```text
cd ceg/ontology
.venv/bin/python -m pytest -p no:cacheprovider
MYPYPATH=../core .venv/bin/python -m mypy --cache-dir=/tmp/ceg-ontology-mypy-final ontology
.venv/bin/python -m ruff check --no-cache ontology tests
.venv/bin/python -m ruff format --check --no-cache ontology tests
```

Results: **70 passed**; mypy clean in 8 source files; Ruff check passed; 16
files formatted.

The first repository-root combined pytest attempt failed during ontology test
collection with `ModuleNotFoundError: ontology`; this is the packaging/test
orchestration limitation described above, not a failing module test.

## Recommended next repair task

Repair the ontology validation boundary as specified in
`ceg/ontology/FIX_REPORT.md`: introduce an identifiable/versioned validation
subject, canonical property identity, a distinct validation activity provenance
reference and timestamp, and structured violations. Add collision and
different-input/same-outcome regression tests before graph, evidence, storage,
or API modules consume this contract.
