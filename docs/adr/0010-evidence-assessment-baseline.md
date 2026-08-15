# ADR 0010: Evidence Assessment and Source-Dependence Baseline

## Context
Evidence items bear on claims and may be copied from a common source. Downstream
reasoning and validation must classify evidential bearing and source dependence
auditably (provenance, version, activity, identity), and must abstain rather than
guess when the evidence is under-specified.

Evidence records identify the exact observation revision they interpret, and a
copy edge identifies the exact evidence revision copied. Stable IDs alone are
insufficient because observations and evidence are versioned independently.

## Decision
`assess_evidence` and `assess_dependence` are deterministic baselines over
immutable inputs, each returning a result under a distinct `EvidenceActivity`:

- `assess_evidence` classifies one evidence item's bearing on its claim as
  `SUPPORT` / `WEAKEN` / `NEUTRAL`, mirroring only the *declared* direction of
  the evidence item; it never infers a direction itself. When the item carries no
  declared direction it abstains as `UNKNOWN` with an uncertainty note
  ("unknown is valid").
- `assess_dependence` classifies a set of evidence items as `INDEPENDENT`,
  `DEPENDENT`, or `UNDERSPECIFIED`. Two items sharing a source, or an item
  copying another assessed item, marks dependence (apparent corroboration is
  misleading when several reports copy one source [DONG-ETAL-2009]); the
  dependent items and shared sources are carried for downstream. It abstains
  `UNDERSPECIFIED` when the set is empty or a copy edge references an item
  outside the assessed set (an incomplete dependence graph).

Each result exposes the assessed evidence version(s), not only stable IDs. Each
result's identity binds the activity ID/version and the assessed evidence
kinds/IDs/versions via a bounded stable digest, so revisions and distinct
assessments never collapse to one ID and long IDs cannot overflow the core
limit. Assessment uncertainty reflects the assessment's own epistemic state
(abstention); it is not a copy of the assessed evidence's note, which remains
preserved on the immutable evidence record.

## Alternatives
Inferring bearing from content or treating dependent reports as independent
support were rejected: the module never determines truth and never double-counts
copied sources. Weighting by confidence, consensus, or credentials is forbidden
(the module never equates those with truth).

## Consequences
Results are auditable and versioned; abstention requires downstream to handle
`UNKNOWN` / `UNDERSPECIFIED`. Source dependence is recorded at the evidence set
level for downstream aggregation.

## Research basis
CEG baseline decision; PROV-O lineage and source-dependence research
[W3C-PROV-O-2013; DONG-ETAL-2009]. The EXAMPLES.md cases (failed replication,
copied vs independent evidence) are benchmark targets, not established fact.

## Revisit conditions
A benchmark (EXAMPLES.md) shows the bearing/dependence baselines misclassify a
documented case; then thresholds, aggregation, and per-source weighting become
open decisions.
