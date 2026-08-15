# Knowledge Graph Design

CEG uses typed, versioned nodes and relations for entities, claims, observations, evidence, contexts, models, arguments, provenance events, and epistemic assessments. Separate linked subgraphs expose claim support/attack, evidence lineage, dependency, contextual compatibility, theory approximation, argumentation, and revision.

## Standards posture

RDF 1.2 provides an interoperable graph model and triple terms; OWL 2 formalizes shared vocabularies; SHACL validates RDF graph shapes; PROV-O describes entity/activity/agent lineage [W3C-RDF12-2026; W3C-OWL2-2012; W3C-SHACL-2017; W3C-PROV-O-2013]. A property graph may be operationally convenient for attributed traversals. CEG does not replace these. ADR 0004 keeps the domain model neutral while prototypes test mappings and semantic loss.

## Relation families

`supports`, `contradicts`, `weakens`, and `evidenceFor` require explicit target, context, assessor, method, and provenance. `dependsOn`, `derivedFrom`, `assumes`, `validWithin`, `approximates`, `supersedes`, `attacks`, and `cites` have distinct semantics. Edge types are ontology terms, not free strings.

## Constraints

Identifiers and versions are stable; derived edges name their derivation; contradiction is symmetric only if the ontology declares it; dependency is not assumed acyclic; causal relations are not inferred from correlation [PEARL-2009]; provenance may be append-only while current views are projections.

Ontology shape validation operates on an identified, versioned subject whose
properties retain canonical IDs and whose context is explicit. A separate
validation activity supplies method version, provenance, and time; structured
violations retain property and constraint identity. See [ADR 0006](adr/0006-ontology-validation-boundary.md).

Open decisions include RDF/property-graph canonical form, named-graph semantics, blank-node policy, temporal representation, and scalable path queries. Resolve through fixtures and interoperability tests, not preference.

See [CEG](CONTEXTUAL_EPISTEMIC_GRAPH.md), [Database](DATABASE.md), and [ADR 0004](adr/0004-storage-abstraction.md).
