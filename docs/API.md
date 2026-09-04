# API Contract

## Implemented Python boundaries

The repository has two public Python layers:

1. The local researcher workbench, imported with from ceg import CEG, composes
   claim submission, context/evidence revision, exact dependencies, graph
   projection, lexical retrieval, context comparison, bounded Horn reasoning,
   analysis, provenance inspection, and the teaching-fixture loader.
2. The bounded domain packages expose typed constructors, repository ports,
   workflows, and results for specialist applications. The api package owns
   transport-neutral DTO, authenticated cursor, authorization, mutation, and
   asynchronous operation contracts.

The workbench surface and error table are documented in
[QUICKSTART.md](QUICKSTART.md) and
[DEVELOPER_HANDBOOK.md](DEVELOPER_HANDBOOK.md). Its returned values preserve
canonical domain objects rather than flattening them into dictionaries.

No HTTP server or OpenAPI document is implemented in this repository.

## Future transport resources

Future resource families: `/entities`, `/claims`, `/observations`, `/evidence`, `/contexts`, `/models`, `/arguments`, `/reasoning`, `/novelty`, `/validation`, `/reputation`, and `/provenance`. This is a boundary map, not an OpenAPI implementation.

IDs are opaque and stable; mutations create versions or events. Writes require idempotency keys and preconditions. Collections use stable cursor pagination and declared sort order. Responses include schema version, resource version, provenance link, and epistemic representation with method and context—never a bare universal `truthScore`.

Errors distinguish malformed input, semantic constraint failure, conflict, forbidden transition, unresolved reference, rate limit, and temporary dependency failure. Partial/unknown results are explicit. Async reasoning and validation return operation IDs with deterministic status transitions.

Example claim submission conceptually contains proposition structure, context reference, cited evidence, source attribution, and client idempotency key. It creates a `SUBMITTED` version, not an accepted fact.

Open decisions: protocol style, public/private identifiers, content negotiation, bulk/event interfaces, authorization scopes, and deletion rules for legally restricted data.

See [CEG](CONTEXTUAL_EPISTEMIC_GRAPH.md), [Database](DATABASE.md), and [Security](SECURITY.md).
