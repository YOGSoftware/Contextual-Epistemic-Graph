# Provenance Module — Implementation Report

## Status

COMPLETE for the baseline implementation milestone. Implementation, tests, and
verification are done; the Definition-of-Done audit is attached below. A
benchmark gate and concrete storage adapter remain open (see Deferred Work) —
these are explicitly open decisions per `ceg/provenance/AGENTS.md`, not
blockers for the baseline.

## Implemented

The `ceg/provenance` module owns append-only lineage of entities, activities,
agents, and derivations (PROV-O-aligned [W3C-PROV-O-2013]). It defines:

- **Semantic value records**: `ProvenanceEntity`, `Activity`, `AgentRef`,
  `Derivation`, plus a shared immutable `ProvenanceRecord` envelope carrying
  `Id`, `Version`, `ProvenanceRef`, a UTC timestamp, and an optional
  `Uncertainty` note. Every record requires a provenance reference; missing
  provenance is a typed `MissingProvenanceError`. External text (labels,
  uncertainty reasons) is validated and length-bounded.
- **Resolvable anchors**: `ProvenanceAnchor` owns `PROVENANCE` IDs. Roots use
  `parent=None`; non-roots require an already recorded parent; every appended
  lineage record must reference a recorded anchor.
- **A lineage port**: the abstract `LineageStore` Protocol (append commands,
  point-lookup queries returning `None` for absent ids, and reproducible
  derived index queries).
- **A non-canonical reference implementation**: `InMemoryLineageStore` with
  append-only semantics (idempotent replay, tamper detection via
  `AdversarialInputError`, no deletion), derivation-integrity enforcement
  (no forward references), abstention on absent lookups, and a
  `MAX_RECORDS` capacity bound.

Concrete persistence/storage adapters are owned by the `storage` module and are
out of scope here (port only).

## Files Changed

New (all under `ceg/provenance/`):

- `provenance/activity.py` — `Activity` value record
- `provenance/agent.py` — `AgentRef` value record
- `provenance/derivation.py` — `Derivation` lineage edge record
- `provenance/entity.py` — `ProvenanceEntity` value record
- `provenance/ports.py` — `LineageStore` port (Protocol)
- `provenance/record.py` — shared `ProvenanceRecord` envelope
- `provenance/reference.py` — `InMemoryLineageStore` reference implementation
- `provenance/uncertainty.py` — `Uncertainty` note
- `provenance/__init__.py` — public package surface (`__all__`)
- `pyproject.toml` — package metadata + pytest config
- `tests/conftest.py` — shared helpers/fixtures
- `tests/test_core_integration.py` — cross-module contract with core
- `tests/test_dependencies.py` — dependency-boundary scan
- `tests/test_derivation.py` — derivation lineage semantics
- `tests/test_records.py` — value-type invariants (incl. Uncertainty)
- `tests/test_reference.py` — lineage store behavior
- `docs/adr/0007-provenance-lineage-port.md` — ADR for the port/adapters boundary

## Public Interfaces

Exposed from `provenance` (`__all__`): `Activity`, `AgentRef`, `Derivation`,
`InMemoryLineageStore`, `LineageStore`, `ProvenanceEntity`, `ProvenanceRecord`,
`ProvenanceAnchor`, `Uncertainty`.

`LineageStore` (Protocol) commands/queries:

- `append_entity(entity)`, `append_activity(activity)`, `append_agent(agent)`,
  `append_derivation(derivation)` — return the stored immutable record
- `append_anchor(anchor)` and `anchor(id)`/`anchors()` — bootstrap and resolve
  the records addressed by `ProvenanceRef`
- `entity(id)`, `activity(id)`, `agent(id)`, `derivation(id)` — point lookup,
  `None` on absent (abstention)
- `derivations(entity)` — derivations whose `derived` is `entity` (forward lineage)
- `entities()`, `activities()`, `agents()`, `all_derivations()` — reproducible
  derived projections

Each value record carries `id`, `version`, `provenance`, `timestamp`,
`uncertainty` (base) plus domain fields; construction validates Id kinds,
non-empty/length-bounded labels and reasons, distinct derived/used, and requires
provenance.

## Important Decisions

1. **Port, not persistence.** Provenance defines the `LineageStore` port and a
   non-canonical in-memory reference; concrete storage adapters are owned by
   `storage`. Documented in `docs/adr/0007-provenance-lineage-port.md`.
2. **Append/version oriented, immutable by id.** Re-appending equal content is
   an idempotent replay (returns the stored record; timestamps are not part of
   content identity); re-appending different content is tampering
   (`AdversarialInputError`); no delete. Derived indexes are reproducible
   projections, never canonical.
3. **Derivation-integrity (no forward references).** A derivation must reference
   entities/activity already recorded in the store, else typed
   `MalformedInputError`.
4. **Abstention = absence.** Point lookups of unrecorded ids return `None`
   ("unknown is valid"); uncertainty is an explicit optional note, never a
   certainty claim.
5. **Typed failures from core.** Malformed input, missing provenance, adversarial
   tamper, and resource limits surface core error types unchanged across the
   boundary.
6. **Untrusted external text.** Labels and uncertainty reasons are validated and
   length-bounded (`MAX_LABEL_LENGTH`/`MAX_REASON_LENGTH = 1024`) to bound
   denial-of-service and leakage via the append store.

## Dependency Assumptions

- Consumes only `core` (`Id`, `IdKind`, `Version`, `ProvenanceRef`, error types)
  plus stdlib (`dataclasses`, `datetime`, `typing`, `__future__`). Verified by
  `tests/test_dependencies.py` and by review.
- No import of downstream consumers, economics, governance, storage adapters,
  API DTOs, research, notebooks, or simulations.
- Serves `evidence`, `validation`, `storage` per `docs/MODULE_MAP.md`; these are
  consumers, not dependencies, so no forbidden dependency exists.
- No circular dependencies (record → uncertainty; reference → four domain
  types; `__init__` aggregates).

## Tests Added

`tests/` cover normal construction, invariant checks (Id kinds, distinct
derived/used, non-empty labels), edge cases (optional activity/label/agent,
absent-lookup abstention), failure/adversarial cases (missing provenance,
malformed input, self-derivation, tamper detection, unrecorded derivation
references, resource limits), dependency-boundary contracts (core integration +
forbidden-import scan), and regression tests (replay-at-capacity idempotency;
oversized label/reason caps). No golden fixtures from `docs/EXAMPLES.md` apply —
the provenance `AGENTS.md` lists them only as suggested fixtures and the
EXAMPLES.md rows are novelty/validation fixtures, not provenance records.

## Verification Commands

Run from `ceg/provenance/` with the module's `.venv`:

- `ceg/provenance/.venv/bin/python -m pytest -p no:cacheprovider`
- `MYPYPATH=../core .venv/bin/python -m mypy --cache-dir=/tmp/ceg-provenance-mypy provenance`
- `ceg/provenance/.venv/bin/python -m ruff check --no-cache provenance tests`
- `ceg/provenance/.venv/bin/python -m ruff format --check --no-cache provenance tests`
- Dependency baseline: `ceg/core/.venv/bin/python -m pytest -p no:cacheprovider`

## Verification Results

- **pytest (provenance): 48 passed** in the integration audit rerun.
- **mypy (provenance):** `Success: no issues found in 9 source files`.
- **ruff check:** `All checks passed!`.
- **ruff format --check:** `15 files already formatted`.
- **core baseline:** `68 passed`.

All implemented gates are green. The audit also added malformed lookup and
cross-record-category identity regression coverage.

## Known Limitations

- **Baseline semantics only.** No version stacks per id, no forward
  references in derivations, no transitive closure / lineage traversal beyond
  the direct `derivations(entity)` projection.
- **Reference store, not durable.** `InMemoryLineageStore` is non-canonical and
  in-memory; durability, indexing, and concurrency are `storage` concerns.
- **No benchmark.** Per AGENTS.md, benchmark algorithm/backend choice and
  performance tradeoffs remain open until benchmarked; documented rather than
  guessed.

## Deferred Work

- Concrete persistence adapter in `storage` (implements `LineageStore`).
- Benchmark for provenance: dataset/version/license, baseline, metrics, resource
  cost, and calibration per AGENTS.md "Benchmark Requirements".
- Version stacks / forward-reference and transitive-lineage extensions if
  interoperability fixtures require them (see ADR 0007 revisit conditions).
- No provenance-specific ADR existed before; ADR 0007 now records the
  port/adapters boundary.

## Contract Changes

No cross-module contract change: `core -> provenance` is a new, unidirectional
production dependency; existing implemented modules (`core`, `ontology`) are
unchanged. No consumer module is modified. ADR 0007 records the new port
boundary as required by the root `AGENTS.md`.

## Security Notes

- All external text (labels, uncertainty reasons) is treated as untrusted:
  validated as non-empty `str` and length-bounded to prevent unbounded memory
  growth via the append store (DoS).
- Tampering is detected: reusing an immutable id with different content raises
  `AdversarialInputError`; no record is ever overwritten or deleted.
- Replay is idempotent and does not consume capacity (regression-tested).
- Capacity is bounded (`MAX_RECORDS`) with a typed `ResourceLimitError`.
- Absent lookups abstain (`None`) rather than leaking or inventing records.
- No secrets or economic incentives are involved; epistemic outcomes are never
  equated with confidence, consensus, credentials, or wealth.

## Definition-of-Done Audit

Per `ceg/provenance/AGENTS.md` "Definition of Done". Classifications:

- **Owned behavior works through public contracts — PASS.** All four value
  records and the `LineageStore` port/reference are exercised through public
  APIs; evidence: `tests/test_records.py`, `tests/test_derivation.py`,
  `tests/test_reference.py`, `tests/test_core_integration.py` (46 passed).
- **Tests pass — PASS.** Unit, invariant, edge, failure/adversarial,
  dependency-boundary, and regression tests all pass (46 passed); mypy, ruff,
  and format gates pass.
- **Benchmark gates — PARTIAL.** No provenance benchmark exists; AGENTS.md marks
  benchmarks as an open decision until benchmarked (Deferred Work). Not a
  blocker for the baseline.
- **Provenance/failures are visible — PASS.** Every record requires
  `ProvenanceRef` (missing → `MissingProvenanceError`); uncertainty is carried;
  abstention returns `None`; tamper/replay/capacity failures are typed and
  cross the boundary unchanged. Evidence: `record.py`, `reference.py`, and the
  adversarial tests.
- **Docs/ADR are current — PASS.** `docs/MODULE_MAP.md` documents provenance
  (owner, objects, deps, consumers); `docs/REFERENCES.md` carries
  [W3C-PROV-O-2013]; `docs/adr/0007-provenance-lineage-port.md` records the
  port/adapters boundary; ADR 0006 already names provenance as the lineage
  owner.
- **No forbidden dependency or cross-module redesign — PASS.** Imports are
  `core` + stdlib only; verified by `tests/test_dependencies.py` and review. No
  consumer module redesigned.

**Conclusion:** No DoD item is NOT IMPLEMENTED. The only PARTIAL item (benchmark
gates) is an explicitly documented open decision, so the baseline may be marked
COMPLETE without a benchmark.
