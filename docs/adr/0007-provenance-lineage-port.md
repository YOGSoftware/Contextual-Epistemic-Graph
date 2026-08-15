# ADR 0007: Provenance Defines a Lineage Port; Persistence Stays in Storage

ADR 0009 extends this decision with resolvable `ProvenanceAnchor` records,
explicit root bootstrap semantics, and canonical activity/derivation ID kinds.
ADR 0012 supersedes the ID-only replay and point-lookup details with immutable
revision histories, exact/latest/history queries, a typed stale policy, and
version-pinned derivation links. The port/persistence boundary here remains in
force.

## Status

Accepted for the implemented provenance milestone on 2026-08-14.

## Context

The `provenance` module owns append-only lineage of entities, activities,
agents, and derivations (PROV-O-aligned [W3C-PROV-O-2013]). Its contract
forbids owning persistence technology and forbids importing downstream modules
or concrete storage adapters. It must expose auditable, versioned records and
append/version-oriented lineage while leaving persistence to the `storage`
module.

## Decision

Provenance defines immutable semantic value records (`ProvenanceEntity`,
`Activity`, `AgentRef`, `Derivation`, plus a shared `ProvenanceRecord` envelope
carrying `Id`, `Version`, `ProvenanceRef`, timestamp, and optional
`Uncertainty`), and an abstract append-only `LineageStore` Protocol port.

A non-canonical, in-memory reference implementation (`InMemoryLineageStore`)
implements the port for tests and demonstration:

- records are immutable by `(Id, Version)`: re-appending equal content is an
  idempotent replay, re-appending conflicting content is tampering, and only a
  strictly newer version extends a stable ID's history; there is no delete;
- an ID cannot be reused across entity, activity, agent, and derivation record
  categories in the reference store;
- a derivation must reference entities/activity already recorded (no forward
  references in this baseline), otherwise a typed `MalformedInputError`;
- exact and latest point lookups return `None` when absent (abstention:
  "unknown is valid"); per-ID history queries return immutable tuples;
- derived index queries are reproducible projections over the appended records;
- a capacity bound (`MAX_RECORDS`) raises `ResourceLimitError`.

Persistence adapters are owned by the `storage` module; provenance imports only
`core` plus stdlib, and never imports economics/governance/downstream consumers.

## Migration and impact

This is a new module; no existing implemented module is changed. Consumers
(`evidence`, `validation`, `storage`) implement or adapt the `LineageStore`
port. `core -> provenance` is the only production dependency, per
docs/MODULE_MAP.md.

## Alternatives

- Have provenance own concrete persistence (e.g. SQL/files): rejected because
  persistence technology is owned by `storage` per the module contract.
- Make records mutable or allow overwrite-by-id: rejected because lineage is
  append/version oriented and derived indexes must stay reproducible.
- Allow forward references in derivations: rejected because this baseline
  enforces recorded entities/activity for lineage integrity.

## Consequences

Lineage is auditable and safe to pass to downstream modules, with explicit
typed failure on missing provenance, malformed input, tampering, and resource
limits. Concrete storage durability and indexing policy remain open in
`storage`.

## Research basis

This is a CEG architecture decision informed by PROV-O entity/activity/agent
and wasDerivedFrom modeling [W3C-PROV-O-2013].

## Revisit conditions

Revisit if interoperability fixtures show that forward references or a
provenance activity port for validation are required. Version stacks are now
defined by ADR 0012.
Do not reintroduce mutable or overwrite-by-id lineage semantics.
