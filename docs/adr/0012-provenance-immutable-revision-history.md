# ADR 0012: Provenance Uses Immutable, Monotonic Revision Histories

## Status

Accepted on 2026-08-15. This ADR supersedes the ID-only replay and point-lookup
parts of ADR 0007; its port/persistence boundary remains unchanged.

## Context

Lineage records already carried a stable `Id` and a `Version`, but the
reference store keyed records only by `Id`. A newer version therefore looked
like hostile reuse, exact historical lookup was impossible, and a derivation
could name only the stable identities of its entities and activity. Replaying
the same lineage after later revisions could silently resolve different input
records.

CEG must retain immutable source history and expose stale-version failures
explicitly. `core.Version` already provides the repository's ordering and
`StaleVersionError`; provenance should consume those types rather than define
duplicates.

## Decision

Every lineage category stores an immutable history keyed by `(Id, Version)`.
The `Id` is stable identity; the pair is revision identity.

Append policy is uniform across anchors, entities, activities, agents, and
derivations:

- equal content at an existing `(Id, Version)` is an idempotent replay;
- different content at an existing `(Id, Version)` is tampering and raises
  `AdversarialInputError`;
- an absent version lower than the latest stored version is stale and raises
  `StaleVersionError`;
- only a strictly newer version extends history; version gaps are allowed;
- capacity counts immutable revisions, not stable IDs.

The strict monotonic policy deliberately rejects late insertion of an older
revision. Import adapters that receive unordered history must sort and validate
it before appending; they must not rewrite already accepted store history.

The `LineageStore` port exposes separate operations for:

- exact lookup: `anchor/entity/activity/agent/derivation(id, version)`;
- latest lookup: `latest_anchor/entity/activity/agent/derivation(id)`;
- complete per-ID history: `anchor/entity/activity/agent/derivation_history(id)`.

Plural projections (`anchors`, `entities`, `activities`, `agents`, and
`all_derivations`) return every stored revision in deterministic append order.
Absent exact/latest lookups return `None`; absent histories return an empty
tuple. Lookup type/kind errors remain typed malformed inputs.

Derivation links are version-pinned values. `derived` and `used` are
`EntityRevisionRef`; optional `activity` is `ActivityRevisionRef`. Appending a
derivation requires each exact referenced revision to exist, retaining the
no-forward-reference rule from ADR 0007. The `derivations` index accepts an
`EntityRevisionRef` and therefore never mixes derivations of different entity
revisions. Derived and used references must be distinct revisions; they may
share a stable entity ID so lineage can explicitly relate revision 2 to
revision 1 of that entity.

`ProvenanceRef` remains a core stable-anchor reference and is not silently
reinterpreted as a revision reference. The store uses latest-anchor lookup only
to establish that its stable identity exists; consumers needing anchor history
use the exact/history APIs. Changing the cross-repository `ProvenanceRef` shape
is outside this repair and would require a separate ADR.

## Migration and impact

This is a breaking pre-release port migration:

- ID-only `anchor/entity/activity/agent/derivation(id)` calls must choose an
  exact version or the corresponding explicit `latest_*` query;
- `Derivation` constructors must wrap target IDs and versions in the new
  revision-reference values;
- storage adapters must persist revision keys and implement exact, latest, and
  history queries with the stale policy above;
- the in-memory reference store preserves all accepted revisions and never
  overwrites older values.

Ontology/context/evidence/models records do not import provenance and require
no domain-contract change. Integration code that resolves a stable
`ProvenanceRef` now calls `latest_anchor` explicitly.

## Alternatives

- **Latest-only overwrite:** rejected because it destroys audit history.
- **ID-only derivation links:** rejected because replay becomes ambiguous after
  entity or activity revisions.
- **Allow arbitrary out-of-order append:** rejected for this bounded port
  because stale-operation handling would become adapter-specific; ordered bulk
  import belongs in a future application/storage contract.
- **Make `ProvenanceRef` version-pinned in core:** deferred because this repair
  needs exact lineage edges, not a repository-wide provenance-reference
  migration.

## Consequences

Historical lineage is immutable and directly auditable; callers must state
whether they want an exact or latest record; stale writes and tampering have
distinct typed failures; derivations remain stable as newer entity/activity
revisions arrive. Storage adapters have a larger but unambiguous port to
implement.

## Research basis

This is a CEG architecture decision informed by PROV-O lineage identity and
the repository's append-oriented audit policy [W3C-PROV-O-2013].

## Revisit conditions

Revisit if durable storage imports require a transactional, validated bulk
history operation, or if the repository decides that all `ProvenanceRef`
values must pin exact anchor revisions. Never add overwrite-by-ID semantics.
