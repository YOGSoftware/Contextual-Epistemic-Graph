# ceg/evidence — Implementation Report

## Status
**PARTIAL / READY for the deterministic baseline** (smallest correct module per
ceg/evidence/AGENTS.md). All public contracts work, the module test suite passes
(75 tests), lint/type/format gates pass, and the ADR for the assessment baseline
is recorded. Two DoD items are PARTIAL/BLOCKED: the benchmark gate and
golden-fixture tests that load docs/EXAMPLES.md directly. See
"Definition-of-Done Audit" below.

## Implemented
The evidence module owns observations, evidential artifacts, source dependence,
and assessments as immutable, versioned, provenance-bearing value types plus two
deterministic assessment baselines:

- **Observation** — a record that a SOURCE/ENTITY artifact was observed, with a
  validated label.
- **Evidence** — the interpretation of an exact Observation revision as bearing on a CLAIM,
  carrying a SourceLink and an optional *declared* direction (SUPPORT / WEAKEN /
  NEUTRAL); `None` means no direction is stated ("unknown is valid").
- **SourceLink** — one source-dependence edge for an evidence item: its SOURCE
  and, optionally, the exact EVIDENCE revision it copies (distinct from itself).
- **EvidenceAssessment** / **assess_evidence** — the auditable bearing of one
  evidence item on its claim, mirroring only the declared direction and
  abstaining `UNKNOWN` when none is stated.
- **DependenceAssessment** / **assess_dependence** — source-dependence of a set,
  classifying `INDEPENDENT` / `DEPENDENT` / `UNDERSPECIFIED` and avoiding
  double-counting copied or shared-source evidence [DONG-ETAL-2009].
- **Uncertainty** — an optional, validated, length-bounded note carried by
  records and results.

Shared envelope `EvidenceObject` enforces identity (Id), schema/method version
(Version), a provenance reference (missing provenance is a typed failure), a UTC
timestamp, and an optional uncertainty note.

## Files Changed
- `ceg/evidence/evidence/object.py` — shared `EvidenceObject` envelope.
- `ceg/evidence/evidence/observation.py` — `Observation`.
- `ceg/evidence/evidence/source_link.py` — `SourceLink`.
- `ceg/evidence/evidence/evidence_.py` — `Evidence`, `EvidenceDirection`.
- `ceg/evidence/evidence/uncertainty.py` — `Uncertainty`.
- `ceg/evidence/evidence/assessment.py` — `EvidenceActivity`, `EvidenceBearing`,
  `EvidenceAssessment`, `assess_evidence`.
- `ceg/evidence/evidence/dependence.py` — `DependenceRelation`,
  `DependenceAssessment`, `assess_dependence`.
- `ceg/evidence/evidence/__init__.py` — public exports.
- `ceg/evidence/pyproject.toml` — package metadata + pytest config.
- `ceg/evidence/tests/conftest.py` — shared test helpers.
- `ceg/evidence/tests/test_assessment.py`, `test_evidence.py`,
  `test_observation.py`, `test_source_link.py`, `test_uncertainty.py`,
  `test_dependence.py` — unit/invariant/adversarial tests.
- `docs/adr/0010-evidence-assessment-baseline.md` — ADR for the assessment
  baselines (DoD: docs/ADR current).

## Public Interfaces
From `evidence`:
- `Observation(id, version, provenance, artifact, label, timestamp=..., uncertainty=...)`
- `Evidence(id, version, provenance, observation, observation_version, claim, link, direction=None, label, timestamp=..., uncertainty=...)`
- `SourceLink(item, source, copies=None, copies_version=None)`
- `EvidenceDirection` (SUPPORT / WEAKEN / NEUTRAL)
- `EvidenceActivity(id, version, provenance, method, timestamp=..., uncertainty=...)`
- `EvidenceBearing` (SUPPORT / WEAKEN / NEUTRAL / UNKNOWN)
- `EvidenceAssessment(id, version, provenance, evidence, evidence_version, claim, bearing, activity, method, timestamp=..., uncertainty=...)`
- `assess_evidence(evidence, activity) -> EvidenceAssessment`
- `DependenceRelation` (INDEPENDENT / DEPENDENT / UNDERSPECIFIED)
- `DependenceAssessment(id, version, provenance, items, item_versions, relation, dependent=(), sources=(), activity, method, timestamp=..., uncertainty=...)`
- `assess_dependence(items, activity) -> DependenceAssessment`
- `Uncertainty(reason)`

All objects are frozen dataclasses (immutable); subclasses add domain fields with
`kw_only=True`. Derived result IDs are bounded sha256 digests binding activity +
assessed evidence kinds/IDs/versions.

## Important Decisions
- **ADR 0003** (existing): represent observations/evidence independently and link
  assessments to claims — implemented via separate `Observation` / `Evidence` /
  assessment records.
- **ADR 0010** (new): `assess_evidence` mirrors only declared direction and
  abstains `UNKNOWN`; `assess_dependence` classifies source dependence and
  abstains `UNDERSPECIFIED` on empty/incomplete graphs. Neither ever infers a
  truth verdict ("unknown is valid").
- **Assessment uncertainty is the assessment's own**: abstention carries a note;
  a source evidence's uncertainty is preserved on the immutable record, not
  copied onto the derived result. Consistent with the sibling-module convention
  (e.g. context comparison).
- **Result identity** binds activity ID/version and evidence id/version (order-independent
  digest for dependence), deliberately omitting direction/source/copies: the
  classification is carried as data, not folded into identity.
- **Source-dependence semantics** [DONG-ETAL-2009]: a source shared by two or
  more items, or a copy edge, marks dependence; dependent items and shared
  sources are carried so downstream avoids double-counting.

## Dependency Assumptions
Evidence imports only `core` (Id, IdKind, Version, ProvenanceRef, and typed
error types) plus stdlib. `core` is the dependency root; evidence has no imports
from ontology/provenance modules, downstream consumers, research, simulations,
notebooks, API DTOs, storage adapters, or economics. `docs/MODULE_MAP.md` names
evidence as consuming core/ontology/provenance and serving reasoning/validation;
the implemented module uses only core, which is an allowed (not required)
subset. No circular dependency exists (object -> uncertainty;
assessment -> evidence_/object/uncertainty; dependence -> assessment/evidence_/object/uncertainty).

## Tests Added
- `test_observation.py` — valid construction, SOURCE/ENTITY artifacts, Id-kind
  checks, label validation, missing-provenance failure, uncertainty.
- `test_evidence.py` — valid evidence, declared direction, Id-kind checks
  (EVIDENCE/OBSERVATION/CLAIM), link-item match, direction enum, label bounds.
- `test_source_link.py` — direct/copy links, Id-kind checks, copies-distinct,
  immutability.
- `test_uncertainty.py` — valid reason, non-str/empty/oversized rejection,
  immutability.
- `test_assessment.py` — bearing mapping (SUPPORT/WEAKEN/NEUTRAL/UNKNOWN
  abstention), deterministic + version/activity-bound result identity, wrong
  argument types, shared-provenance rejection, value invariants (RESULT kind,
  EVIDENCE/CLAIM kinds, ACTIVITY kind, unknown-is-valid).
- `test_dependence.py` — classification (independent / shared-source /
  copy-edge / empty / outside-set abstention), order-independent deterministic
  identity, version binding, wrong types, duplicate ids, shared provenance,
  resource limits (1024 cap), and `DependenceAssessment` value invariants
  (RESULT kind, EVIDENCE/SOURCE kinds, relation enum, activity kind, method
  bounds, dependent/sources caps, uncertainty).

## Verification Commands
Run from `ceg/evidence` using the module venv, following the per-module gate
pattern in `scripts/verify_core_ontology.sh`:
- `python -m pytest -p no:cacheprovider`
- `MYPYPATH=../core python -m mypy --cache-dir=/tmp/ceg-evidence-mypy evidence tests`
- `python -m ruff check --no-cache evidence tests`
- `python -m ruff format --check --no-cache evidence tests`

## Verification Results
- **pytest**: `75 passed` (module unit + invariant + adversarial suite).
- **mypy**: `Success: no issues found in 15 source files`.
- **ruff check**: `All checks passed!`.
- **ruff format --check**: `15 files already formatted`.
- **Cross-module integration**: **PASS** — the completed-modules integration
  test resolves evidence provenance anchors and verifies evidence/item versions
  survive assessment and dependence results alongside ontology/context/models.
- **Benchmark**: UNVERIFIED — no benchmark harness exists for evidence.

## Known Limitations
- No golden-fixture tests load `docs/EXAMPLES.md` directly; the implemented
  behavior matches the documented cases (failed replication, copied vs
  independent evidence, unknown-is-valid), but fixtures are not wired into the
  test suite.
- `assess_evidence` result identity omits direction/link (documented decision);
  two records sharing id/version/claim but differing in bearing would share a
  result identity — acceptable under the versioned-record contract.
- Assessment uncertainty is not a copy of the source evidence's uncertainty
  (documented decision consistent with sibling modules).
- No benchmark evidence yet: thresholds, aggregation, and per-source weighting
  remain open per AGENTS.md until benchmarked.

## Deferred Work
- Benchmark harness + dataset/version/license, baseline, metrics, confidence
  intervals, calibration, resource cost, subgroup/error analysis, seeds.
- Golden-fixture tests wired to `docs/EXAMPLES.md`.
- Cross-module integration tests once reasoning/validation modules are
  implemented (evidence -> reasoning, validation contract).
- Aggregation / per-source weighting decisions pending benchmark.

## Contract Changes
No change to upstream contracts: evidence consumes only core, whose public
surface already provides all required types. The downstream contract (evidence
serves reasoning, validation) is unchanged and documented in `docs/MODULE_MAP.md`
and ADR 0003/0010. No cross-module redesign; ADR 0010 records the new intra-module
baseline decisions.

## Security Notes
- All external text (labels, methods, uncertainty reasons) is treated as
  untrusted: validated non-empty and length-bounded (label 1 KB, method 256,
  reason 1 KB) to guard denial-of-service.
- Resource limits on assessment inputs (items/dependent/sources capped at 1024)
  bound the dependence computation.
- Derived result IDs use bounded sha256 digests so arbitrarily long evidence IDs
  cannot overflow the core ID limit.
- Adversarial cases covered: wrong types, duplicate IDs, shared provenance,
  missing provenance, oversized inputs, copy edges referencing items outside the
  assessed set, and abstention on under-specified input. No sensitive transitions
  or persistence adapters exist in this module.

## Definition-of-Done Audit
Per `ceg/evidence/AGENTS.md` Definition of Done:

| Requirement | Status | Evidence |
|---|---|---|
| Owned behavior works through public contracts | PASS | `assess_evidence`/`assess_dependence` verified; public interfaces documented in `__init__.py` and module docstrings |
| Tests pass | PASS | pytest `75 passed` (command above) |
| Benchmark gates pass | BLOCKED | no benchmark harness; deferred |
| Provenance/failures visible | PASS | `ProvenanceRef` required on all records; `MissingProvenanceError`, `MalformedInputError`, `ResourceLimitError` typed failures; uncertainty notes on abstention |
| docs/ADR current | PASS | ADR 0003 matches implementation; ADR 0010 added for the assessment baselines |
| No forbidden dependency / cross-module redesign | PASS | evidence imports only core; no economics/notebooks/storage/API imports |

Milestones (AGENTS.md): value types (2) PASS, minimal baseline (3) PASS,
invariants/adversarial tests (4) PASS, terms-and-fixtures (1) PARTIAL (fixtures
exist but not wired into tests), benchmark (5) BLOCKED, document limitations +
stabilize contract (6) PARTIAL (docstrings + ADR + this report).
