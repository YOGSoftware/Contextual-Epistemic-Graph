# API Contract

Future resource families: `/entities`, `/claims`, `/observations`, `/evidence`, `/contexts`, `/models`, `/arguments`, `/reasoning`, `/novelty`, `/validation`, `/reputation`, and `/provenance`. This is a boundary map, not an OpenAPI implementation.

IDs are opaque and stable; mutations create versions or events. Writes require idempotency keys and preconditions. Collections use stable cursor pagination and declared sort order. Responses include schema version, resource version, provenance link, and epistemic representation with method and context—never a bare universal `truthScore`.

Errors distinguish malformed input, semantic constraint failure, conflict, forbidden transition, unresolved reference, rate limit, and temporary dependency failure. Partial/unknown results are explicit. Async reasoning and validation return operation IDs with deterministic status transitions.

Example claim submission conceptually contains proposition structure, context reference, cited evidence, source attribution, and client idempotency key. It creates a `SUBMITTED` version, not an accepted fact.

Open decisions: protocol style, public/private identifiers, content negotiation, bulk/event interfaces, authorization scopes, and deletion rules for legally restricted data.

See [CEG](CONTEXTUAL_EPISTEMIC_GRAPH.md), [Database](DATABASE.md), and [Security](SECURITY.md).
