# ADR 0009: Canonical Record Identities, Resolvable Provenance, and Context Vocabulary

## Status

Accepted on 2026-08-15 for the completed-module contract migration.

## Context

Implemented modules overloaded `ENTITY` and `CONTEXT` IDs for activities,
derivations, and results. `ProvenanceRef` required a `PROVENANCE` ID, but the
lineage port had no record that could own or resolve one. Context dimensions
used local string keys and definitions despite ontology owning shared
vocabulary. These gaps allowed category collisions, dangling audit anchors, and
silent vocabulary alignment by equal display text.

## Decision

Core defines stable kinds for ontology records, activities, derivations, and
derived results. Domain modules use those kinds at construction boundaries.

Provenance defines `ProvenanceAnchor`, addressed by a `PROVENANCE` ID. A root
anchor has `parent=None`; a non-root anchor has a parent `ProvenanceRef` that
must already resolve in the append-only lineage store. Every entity, activity,
agent reference, and derivation appended to the reference store must have a
provenance reference that resolves to an anchor. This explicit root rule ends
the previous circular self-provenance requirement without weakening references.

Ontology terms/classes/properties/shapes/mappings use their corresponding core
ID kinds. Ontology validation and context comparison activities use `ACTIVITY`;
their results use `RESULT`; provenance activities and derivations use
`ACTIVITY` and `DERIVATION` respectively.

Context consumes ontology directly. A `Dimension` carries a versioned,
provenance-bearing ontology `Property`, not a string key. A contextual
`Definition` carries an ontology `Term`, not a string term name. Comparison
aligns dimensions by canonical property ID and version; equal labels never
imply identity, and ontology mappings are not applied implicitly. Mismatches
return canonical property IDs.

## Migration and impact

This is a breaking pre-release migration. Callers must:

- replace generic activity/result/derivation IDs with their canonical kinds;
- append a root provenance anchor before records and use resolvable references;
- construct ontology vocabulary records with canonical ontology ID kinds;
- pass ontology `Property` and `Term` records into context values;
- inspect mismatched property IDs rather than string keys.

No compatibility overload accepts legacy string dimensions or unresolved
provenance because either would preserve the audited defects.

## Alternatives

- Extensible arbitrary string namespaces: deferred; the bounded enum remains
  appropriate while serialization contracts are pre-release.
- Allow unresolved provenance references: rejected because auditability would
  remain unverifiable.
- Treat equal ontology labels as context alignment: rejected because labels are
  presentation text and may be ambiguous across vocabularies.
- Apply ontology mappings automatically: rejected because mapping acceptance,
  direction, version, and provenance require an explicit future policy.

## Consequences

Identity categories and lineage anchors are globally unambiguous and testable.
Context now has the documented `ontology -> context` dependency. Fixtures are
more explicit, and callers must bootstrap lineage deliberately. The current
closed ID-kind enum will require a versioned migration if new stable record
categories are introduced.

## Research basis

This is a CEG architecture decision informed by PROV-O entity/activity lineage,
RDF/OWL vocabulary identity, and SHACL constraint identity
[W3C-PROV-O-2013; W3C-RDF12-2026; W3C-OWL2-2012; W3C-SHACL-2017].

## Revisit conditions

Revisit the enum if external interoperability requires open namespaces; revisit
context mapping only after explicit mapping-policy fixtures exist. Never infer
canonical identity from labels or permit silent dangling provenance anchors.
