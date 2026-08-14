# ADR 0003: Evidence Is Not a Claim

## Context
A source artifact, observation that it occurred, and interpretation of it have different provenance and revision behavior.
## Decision
Represent observations/evidence independently and link assessments to claims.
## Alternatives
Attach untyped citations directly to claim records.
## Consequences
Supports conflicting interpretations and source-dependence audits at greater modeling cost.
## Research basis
PROV-O lineage and source-dependence research [W3C-PROV-O-2013; DONG-ETAL-2009].
## Revisit conditions
Interoperability prototypes require refined subclasses, not collapse.
