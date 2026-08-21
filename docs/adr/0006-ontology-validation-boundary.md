# ADR 0006: Ontology Validation Uses Identified Subjects and Activities

## Status

Accepted for the implemented ontology milestone on 2026-08-14.

## Context

The first `validate_shape(shape, values)` prototype accepted an anonymous
string-keyed mapping. Its result reused shape provenance/time and derived
identity only from the shape and outcome. Different data could therefore
collapse to the same audit identity, canonical property `Id.kind` was lost, and
the result could not name its subject, context, method activity, or data version.
This conflicted with CEG's derived-state and provenance invariants.

## Decision

CEG ontology validation uses three distinct immutable inputs:

- `Shape`: the versioned constraint definition and its source provenance;
- `ValidationSubject`: identified/versioned data, source provenance, explicit
  exact context ID/version reference (or explicit `None` for both), and
  canonical `Id`-keyed properties;
- `ValidationActivity`: an identified method execution with method version,
  activity provenance, and timestamp.

`ValidationResult` preserves all three identities, the shape and subject
versions, exact context revision, and the activity audit envelope. Result
identity binds the activity identity/version and shape/subject
identities/versions. Activity
provenance must differ from both shape and subject provenance. Violations are
`ConstraintViolation` records with canonical
property identity, constraint index, and `ViolationCode`; human-readable
messages are not machine contracts.

Ontology defines these storage-independent values and does not mint provenance
records or import the future provenance/storage modules. Input and output
cardinalities are bounded with typed `ResourceLimitError` failures.

## Migration and impact

This intentionally replaces:

```python
validate_shape(shape, {"property-name": (value,)})
```

with:

```python
validate_shape(shape, subject, activity)
```

There is no compatibility overload because accepting raw strings would retain
the identity-loss defect. Future graph/evidence/storage/API adapters must build
`ValidationSubject`, preserve canonical property IDs, and obtain a distinct
activity ID/provenance reference before validation. Consumers must inspect
violation codes and property IDs rather than parse violation messages.

The 2026-08-20 integration audit further requires `context_version` whenever
`context` is present; both must be `None` when validation is unscoped. Callers
using the pre-release ID-only context field must supply the exact context
revision. `ValidationResult` carries the same pair.

The root integration fixture is migrated; `core -> ontology` remains the only
production dependency.

## Alternatives

- Hash anonymous mappings into result IDs: rejected because a hash does not
  supply source provenance, version, context, or activity identity.
- Let ontology mint provenance events: rejected because lineage belongs to the
  provenance module.
- Keep raw-string keys as a compatibility overload: rejected because IDs with
  equal values and different kinds would remain ambiguous.

## Consequences

Validation calls are more explicit, but results are auditable and safe to pass
to downstream modules. Callers own activity identity/idempotency policy. The
current context link is opaque but version-pinned; interpretation remains owned
by `context`.

## Research basis

This is a CEG architecture decision informed by SHACL validation reports and
PROV-O separation of entities and activities [W3C-SHACL-2017;
W3C-PROV-O-2013].

## Revisit conditions

Revisit if interoperability fixtures show that a richer validation focus-node
model, graph snapshot identity, nested result paths, or provenance activity port
is required. Do not reintroduce anonymous or string-keyed validation inputs.
