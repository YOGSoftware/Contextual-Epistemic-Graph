# CEG Ontology Module — Implementation Report

## Status

Implemented to the current bounded milestone: immutable vocabulary records,
SHACL-flavoured cardinality/datatype constraints, and an auditable validation
boundary. The earlier validation-boundary defect is resolved by ADR 0006.
Broader SHACL coverage, ontology fixtures, and benchmark milestone work remain
deferred; this module is not presented as a complete SHACL engine.

## Implemented public contract

- `OntologyObject`: shared immutable ID/version/provenance/time/uncertainty
  envelope.
- `Term`, `Class`, `Property`, `Mapping`, and `Shape`: versioned vocabulary
  records with explicit proposed/stable/deprecated/quarantined states where
  applicable.
- `Constraint`: canonical property ID plus cardinality/datatype constraints.
- `PropertyValues`: bounded tuple of values keyed by a canonical `core.Id`.
- `ValidationSubject`: identified/versioned data with source provenance,
  an exact optional `(context, context_version)` reference, and canonical
  property values.
- `ValidationActivity`: identified validation execution with method,
  method/schema version, distinct provenance, and timestamp.
- `ConstraintViolation` and `ViolationCode`: structured violation output;
  messages are presentation detail rather than machine identifiers.
- `ValidationResult`: preserves shape, subject, subject version, exact context
  revision, shape version, activity, method, activity version/provenance/time,
  uncertainty, outcome, and structured violations.
- `validate_shape(shape, subject, activity)`: deterministic PASS/FAIL/UNKNOWN
  validation over immutable inputs.

Vocabulary records use canonical ontology ID kinds; validation activities use
`ACTIVITY` and validation results use `RESULT` per ADR 0009.

All public names are exported from `ontology.__init__`.

## Contract decisions

- Raw string-keyed mappings are intentionally not accepted. This is a breaking
  correction from the initial prototype because raw `.value` lookup loses
  canonical `Id.kind` and permits collisions.
- Result identity binds activity, shape, and subject identities and versions.
  Reusing the same immutable request is idempotent; any input revision changes
  the result identity.
- Validation activity provenance must differ from shape and subject provenance. Ontology
  consumes `ProvenanceRef` but does not mint lineage or import the future
  provenance module.
- Context is preserved as an opaque core ID plus exact `Version`;
  interpretation remains owned by the downstream context module.
- Missing constraints yield `UNKNOWN`; constraint violations yield `FAIL`;
  neither is converted into an exception or universal truth score.
- Vocabulary/shape text, uncertainty, constraints, properties, per-property
  values, violation output, method text, and violation messages are bounded. Limit breaches raise
  `ResourceLimitError`.

See `docs/adr/0006-ontology-validation-boundary.md` for migration and downstream
impact.

## Dependencies

Runtime dependencies are Python stdlib and `ceg-core` only. Ontology imports no
downstream consumer, provenance implementation, economics, governance, storage
adapter, API DTO, research, notebook, or simulation package. The dependency
boundary is enforced by `tests/test_dependencies.py`.

## Verification

From the repository root:

```text
sh scripts/verify_core_ontology.sh
```

The runner executes all eleven completed module suites' pytest, mypy, Ruff check, and
Ruff format gates. The ontology suite covers vocabulary invariants, abstention, quarantine,
malformed/adversarial input, canonical-ID collision resistance, context and
audit-envelope preservation, distinct-subject/activity identity, structured
violations, resource bounds, dependency direction, and `core` integration.
The current ontology suite has **76 passing tests**.

## Migration note

The 2026-08-20 audit hardening makes an existing pre-release context reference
exact: callers that set `ValidationSubject.context` must also set
`context_version`; unscoped subjects set both to `None`. Validation results
preserve the same pair. ADR 0006 and root integration tests record the impact.

## Known limitations and deferred work

- Supported datatypes are `string`, `integer`, `decimal`, and `boolean`.
- Constraints do not yet cover nested shapes, focus-node paths, logical
  operators, RDF term categories, or the broader SHACL report vocabulary.
- Values are immutable tuples but their contained Python objects are not deeply
  normalized or serialized by ontology; adapters must supply domain-safe
  immutable values.
- Activity IDs and provenance references are supplied by callers. A future
  provenance adapter may implement a minting port without changing ontology's
  dependency direction.
- The opaque exact context reference does not validate context compatibility.
- No ontology benchmark dataset or golden fixture set is published yet.

## Definition-of-done assessment

Audit result: **PASS / READY** for the bounded deterministic-validation
milestone. Owned behavior, typed public contracts, provenance/failure visibility,
dependency direction, ADR documentation, and implemented test/type/lint/format
gates pass. The semantic-classifier benchmark condition is not applicable to
this deterministic validator. The module remains bounded rather than claiming
complete SHACL or interoperability coverage.
