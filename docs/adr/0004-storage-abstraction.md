# ADR 0004: Keep the Domain Storage-Independent

## Context
RDF stores, property graphs, relational/event stores, vectors, and object stores serve different workloads.
## Decision
Domain modules own repository ports; adapters and derived indexes live in storage/retrieval.
## Alternatives
Make one database model canonical now.
## Consequences
Portability and testability improve; mappings and performance require explicit tests.
## Research basis
Standards interoperability requirements [W3C-RDF12-2026; W3C-OWL2-2012].
## Revisit conditions
A validated workload requires semantics impossible to preserve through ports.
