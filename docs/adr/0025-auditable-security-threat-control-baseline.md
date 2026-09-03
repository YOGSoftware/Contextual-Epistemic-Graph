# ADR 0025: Auditable Security Threat and Control Baseline

Date: 2026-08-31

Status: Accepted for the bounded security v1 contract.

## Context

`docs/SECURITY.md` calls for threat models spanning infrastructure,
epistemic, economic, AI, and governance risks. The security module is a
cross-cutting constraint, but importing every constrained domain would reverse
dependency direction and create cycles. Control documentation must also avoid
claiming that a declared or evidenced control is empirically effective.

The repository already uses `core` values for canonical identity, version,
provenance, UTC records, and typed failures. In this ADR, “no upstream domain”
means that security depends on no feature module; using the stable `core` value
foundation does not give security authority over any domain's truth semantics.

## Decision

The `security` package imports only `core` and defines:

- immutable `Threat`, `Control`, `Finding`, `Incident`, and `RiskAcceptance`
  records with security-namespaced canonical IDs;
- generic `RevisionRef` values carrying exact identity, version, and
  provenance, so a threat can constrain any versioned asset without importing
  its module;
- a separate, identified `SecurityActivity` for method version, actor, time,
  and activity provenance;
- a deterministic structural control-inventory baseline with four outcomes:
  explicit evidence present, control declared, gap, and unknown;
- complete-inventory evidence as the precondition for a gap; an incomplete
  inventory always abstains as unknown;
- injected authorization and exact-reference resolution for incident recording
  and time-bounded risk acceptance;
- an append/version-oriented repository port and a bounded in-memory reference
  used only as a contract oracle.

Canonical IDs reuse existing `core.IdKind` categories with unambiguous
namespaces instead of expanding the shared taxonomy: threats and controls are
entities, findings and incidents are results, risk acceptances are decisions,
and assessment activities are activities.

## Epistemic status

This is a CEG design decision and a conservative structural baseline, not an
established detection or risk-estimation algorithm. “Evidence present” means
only that the control revision links an exact evidence revision. It does not
establish control effectiveness, attack absence, truth, or calibrated risk.
No numeric risk score, automatic detector, or cross-module policy is defined.

## Consequences

Applications resolve generic exact references and provide authorization; they
may persist the immutable values through storage codecs and project them
through API DTOs without either module becoming canonical. Stable revision
identity and provenance cross those boundaries unchanged. Durable storage,
transport, actor authentication, key management, detector implementations,
red-team orchestration, and organizational approval policy remain adapters or
future evidence-backed decisions.

## Revisit conditions

Revisit the classification contract only with a versioned corpus demonstrating
new outcome semantics. Revisit shared identity kinds only if namespace-based
identity becomes ambiguous across multiple implemented modules. Never treat a
credential, consensus, control declaration, linked artifact, or benchmark
contract label as proof of truth or security effectiveness.
