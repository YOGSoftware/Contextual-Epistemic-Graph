# ADR 0024: Transport-Neutral External API Boundary

Date: 2026-08-31

Status: Accepted for the bounded API v1 contract.

## Context

`docs/API.md` requires stable opaque identities, explicit resource and schema
versions, provenance, contextual/epistemic representations, idempotent writes,
preconditions, stable cursor pagination, typed errors, authorization, and
deterministic asynchronous operations. Protocol style, content negotiation,
and application-service orchestration remain open. API DTOs must not become
canonical domain objects or persistence records.

## Decision

The `api` package imports only `core` and defines a transport-neutral boundary:

- immutable `ResourceDTO`, exact `ResourceRevision`, links, explicit
  method-scoped `EpistemicDTO`, and immutable JSON-safe fields;
- explicit `MutationRequest` values requiring idempotency keys and either an
  absent-resource or exact-version precondition;
- HMAC-authenticated opaque cursors binding collection, declared order, exact
  last resource revision, provenance, and schema version;
- injected least-privilege authorization for mutations and operation changes;
- versioned asynchronous `Operation` values with monotonic revisions and a
  small deterministic transition graph;
- stable `APIError` codes that map typed failures without exposing raw internal
  exception text.

Projection from application/domain results is explicit: callers provide the
external fields, context reference, epistemic representation, and uncertainty.
The API never introspects a domain graph or guesses truth, context, or method
semantics. A bare `truthScore` field is rejected.

## Consequences

HTTP/OpenAPI/GraphQL, authentication providers, storage, rate-limit backends,
idempotency stores, and application services remain adapters outside this
module. External documents are JSON-compatible copies and cannot mutate the
immutable DTO. Errors may omit provenance when failure occurs before a
provenance anchor is resolved, but always carry a bounded trace identifier.

No shared identity kind or upstream public contract changes.

## Revisit conditions

Revisit protocol encoding, cursor expiry/key rotation, public/private IDs,
bulk/event streams, deletion/redaction, or content negotiation only after
application workloads and threat tests justify a versioned contract. Never
collapse domain objects into DTOs, accept unsigned cursors, silently relax
write preconditions, or expose a universal truth score.
