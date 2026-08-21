# core Implementation Report

## Status

COMPLETE (bounded module: stable identifiers, versions, epistemic-state value types).

## Implemented

Typed, immutable value types and a typed failure hierarchy for the CEG `core`
module, implemented as a Python package under `ceg/core/core/`. This is the
first implementation in the repository (the rest of the repo is
specification-only), so `core` also establishes the language/tooling convention.

## Files Changed

- `ceg/core/pyproject.toml` — package metadata + pytest config (`pythonpath=["."]`, `testpaths=["tests"]`).
- `ceg/core/core/__init__.py` — public exports.
- `ceg/core/core/errors.py` — typed `CoreError` hierarchy.
- `ceg/core/core/ids.py` — `IdKind`, `Id` (stable identifiers).
- `ceg/core/core/version.py` — `Version` (comparable semver), `Versioned[T]` (auditable versioned result).
- `ceg/core/core/epistemic.py` — sealed `EpistemicState` set.
- `ceg/core/core/relations.py` — `RelationKind` enum.
- `ceg/core/core/provenance.py` — `ProvenanceRef` (minimal provenance anchor).
- `ceg/core/tests/test_{ids,version,epistemic,relations,errors}.py` — 68 tests.
- `ceg/core/.venv/` — project-local virtualenv (pytest 9.1.1, mypy, ruff).

## Public Interfaces

- `Id(kind: IdKind, value: str)` — immutable, hashable stable identity; validates input (untrusted external text): non-empty, no control/format characters or unicode separators, length bounded (`MAX_ID_LENGTH = 1024`).
- `Version(major, minor, patch, prerelease)` — comparable semantic version (ordering by major/minor/patch).
- `Versioned[T](value, version, provenance, timestamp)` — auditable, versioned result consumed by all modules; requires a `Version` and a `ProvenanceRef`.
- `EpistemicState` — sealed base carrying `target/method/version/provenance/timestamp` (every derived state identifies inputs, method, version, and time). Subclasses: `CategoricalState(TruthValue)`, `ProbabilisticState(probability)`, `IntervalState(lower, upper)`, `ArgumentState(Acceptability)`, `UnresolvedState(reason)`.
- `RelationKind` — canonical classifications from `docs/EXAMPLES.md` (DUPLICATES, PARAPHRASE, LEMMA, NOVEL_CLAIM, NEW_PROOF, REFINEMENT, NEW_CONTEXT, CONTRADICTION, CONTEXT_MISMATCH, APPROXIMATES, COMPATIBLE, COMPETING, UNRESOLVED, UNDERSPECIFIED, ATTRIBUTED, QUARANTINED).
- `ProvenanceRef(record: Id)` — reference to a PROVENANCE-kind Id.
- `IdKind` includes canonical ontology record, activity, derivation, and result
  categories per ADR 0009 plus graph/node/edge/path/subgraph/query categories
  per ADR 0013, storage event/snapshot categories per ADR 0014, and retrieval
  candidate/ranking/index-version categories per ADR 0018; downstream
  constructors enforce them.
- `CoreError` hierarchy: `MalformedInputError`, `AmbiguityError`, `MissingProvenanceError`, `UnsupportedSemanticsError`, `StaleVersionError`, `AdversarialInputError`, `ResourceLimitError`.

## Important Decisions

- **Python/stdlib only.** No runtime dependencies (core has no upstream deps); `dataclasses` + `typing` give typed immutable value objects.
- **Abstention is a result, not an error.** `UnresolvedState` and `TruthValue.UNKNOWN` are first-class valid values; errors are separate (`CoreError`).
- **Probability is bounded belief, not truth.** `ProbabilisticState` requires a finite `[0,1]` probability and is never a categorical verdict.
- **Provenance is required.** Every versioned result and epistemic state rejects missing or wrong-typed provenance (`MissingProvenanceError` / `MalformedInputError`).
- **Id validation treats input as untrusted** (control/format chars, length bound) per the core security requirement.
- **Prerelease tags are informational** and do not participate in Version ordering (CEG defines no release-policy ordering).

## Dependency Assumptions

- No upstream dependencies (core is the dependency root). No downstream, economics, or storage imports. Import graph is one-directional: errors → ids → provenance → version → epistemic.
- Language/tooling: Python 3.14 + pytest in a project-local venv; mypy + ruff for type/lint/format. Recorded in `pyproject.toml` and `DEVELOPMENT.md` convention.

## Tests Added

- `test_ids.py`: construction, equality/hash, immutability; empty/non-str/non-kind/control-char/C1/unicode-separator rejection; overlong → `ResourceLimitError`; injection strings treated as inert values.
- `test_version.py`: defaults, equality, ordering, prerelease non-participation, hash; negative/non-int/bool components, bad and empty prerelease rejection; `Versioned` missing/wrong-typed version/provenance.
- `test_epistemic.py`: each state's kind/inputs/method/version/provenance/timestamp; UNKNOWN valid; probability endpoints/bounds/finiteness; interval bounds; Dung acceptability; UNRESOLVED as valid result; base abstract; missing/wrong-typed provenance/version/timestamp.
- `test_relations.py`: canonical EXAMPLES.md classifications present; abstention kinds valid; enum stability; ProvenanceRef validation.
- `test_errors.py`: every failure mode is a `CoreError` subclass; abstention is not an error.

## Verification Commands

```
cd ceg/core
.venv/bin/python -m pytest
.venv/bin/python -m mypy core/
.venv/bin/python -m ruff check core/
.venv/bin/python -m ruff format --check core/
```

Setup: `python3 -m venv .venv && .venv/bin/python -m pip install pytest mypy ruff`.

## Verification Results

- pytest: 68 passed.
- mypy: "Success: no issues found in 7 source files".
- ruff check: "All checks passed!".
- ruff format --check: "7 files already formatted".

## Known Limitations

- Datetimes are type-validated but timezone awareness is not enforced.
- `inputs` on `EpistemicState` is a trivial alias of `target` (API sugar).
- `_now()` is duplicated in `version.py` and `epistemic.py` (harmless).
- Equality of `Version` ignores `prerelease` (documented, tested).
- Shared `EpistemicState` validation is exercised through one subclass (`CategoricalState`); the same `__post_init__` runs for all subclasses.

## Deferred Work

- Benchmark fixtures from `docs/EXAMPLES.md` (executable fixtures are a future milestone; the classifications and value types they exercise are implemented).
- Further downstream contract tests as unfinished consumers are implemented;
  the current eleven-module integration suite exercises core identity, version,
  provenance, error, context, evidence, models, graph, storage, reasoning, and
  retrieval, and novelty boundaries.

## Contract Changes

ADR 0009 expands the pre-release `IdKind` taxonomy and migrates completed
modules away from overloaded `ENTITY`/`CONTEXT` activity and result IDs.
ADRs 0013, 0014, and 0018 add graph-, storage-, and retrieval-owned identity
categories.

## Security Notes

- External text is treated as untrusted: Id rejects control/format chars, unicode separators, and overlong values (DoS bound); injection strings are inert values.
- Probability/interval reject non-finite and out-of-range values (`NaN`/`Inf`).
- `bool`-as-int version components are rejected as adversarial input.
- Provenance must be a real reference; missing/wrong provenance is a typed failure.

## Definition-of-Done Audit

| Requirement | Verdict | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | pytest 68/68; value types construct and validate through public interfaces |
| Typed interfaces | PASS | mypy clean; frozen dataclasses + enums + generic `Versioned[T]` |
| Tests at appropriate level | PASS | 68 tests across ids/version/epistemic/relations/errors incl. adversarial/security |
| Invariants preserved (identity, uncertainty, provenance, unknown valid) | PASS | identity-preserving Ids; `UnresolvedState`/`TruthValue.UNKNOWN` valid; provenance required; probability never truth |
| Failure modes produce typed failure or abstention | PASS | `CoreError` hierarchy + `UnresolvedState` abstention; tests for each |
| Provenance and failure semantics covered | PASS | `ProvenanceRef` + `MissingProvenanceError`; tests |
| Security (untrusted input, DoS, adversarial) | PASS | control-char/length guards, NaN/Inf, bool-int rejection; tests |
| No forbidden dependency (no economics/downstream/storage) | PASS | import graph strictly core-internal |
| No cross-module redesign | PASS | only `ceg/core/**` touched |
| Documentation updated | PASS | this report; `pyproject.toml`; module docstrings |
| Benchmark evidence where a semantic classifier is involved | N/A | no semantic classifier implemented (value types only) |
