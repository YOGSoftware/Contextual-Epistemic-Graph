# Storage Agent Guide

## Mission

Own technology-neutral persistence adapters and migrations.

## Scope

Specify and implement only this responsibility behind small, typed, versioned interfaces.

## Non-Goals

Do not make a persistence technology canonical domain policy, and do not own API transport, unrelated domain policy, validation truth decisions, or economic incentives unless named in the mission. Concrete adapters remain behind technology-neutral ports.

## Research Questions

Which semantics are stable? When must the module abstain? Which assumptions and benchmark cases expose failure?

## Domain Objects

RepositoryAdapter; TransactionalRepositoryAdapter; MigrationAdapter; Record; Event; BlobRef; Snapshot; PayloadCodec; SchemaMigration; Principal; AuthorizationPolicy.

## Public Interfaces

Expose commands/queries and immutable results for these objects; carry method/schema versions, provenance references, uncertainty, and explicit errors. Do not commit implementation details before experiments.

## Inputs

Versioned values from: domain-defined ports, core.

## Outputs

Auditable, versioned results consumed by: API and applications.

## Invariants

Preserve identity, context, uncertainty, and provenance; never equate confidence, consensus, credentials, or wealth with truth; unknown is valid.

## Dependencies

Allowed upstream: domain-defined ports, core.

## Forbidden Dependencies

No imports from downstream consumers, research, simulations, notebooks, API DTOs, or concrete storage adapters. Epistemic code never imports economics.

## Data / Persistence Requirements

Define ports, semantic records, and adapters behind those ports. Storage is append/version oriented; derived indexes are reproducible and non-canonical. The bounded local SQLite adapter and migration contract are governed by ADR 0015.

## Failure Modes

Malformed or incompatible inputs, ambiguity, missing provenance, unsupported semantics, stale versions, adversarial data, and resource limits must produce typed failure or abstention.

## Security Considerations

Treat all external text and artifacts as untrusted. Enforce least privilege, audit sensitive transitions, and test manipulation, replay, leakage, and denial-of-service cases.

## Research Basis

See docs/REFERENCES.md; follow citation keys in docs/REFERENCES.md. Label CEG proposals and heuristics explicitly.

## Suggested Tests

Unit and property tests for invariants; contract tests for dependencies; malformed, adversarial, versioning, provenance, and abstention cases; golden fixtures from docs/EXAMPLES.md.

## Benchmark Requirements

Publish dataset/version/license, baseline, metrics, confidence intervals, calibration where relevant, resource cost, subgroup/error analysis, and reproducible seeds.

## Implementation Milestones

1. Confirm terms and fixtures. 2. Define ports/value types. 3. Implement a minimal baseline. 4. Add invariants/adversarial tests. 5. Benchmark. 6. Document limitations and stabilize the contract.

## Definition of Done

Owned behavior works through public contracts; tests and benchmark gates pass; provenance/failures are visible; docs/ADR are current; no forbidden dependency or cross-module redesign exists.

## Open Decisions

Distributed/backend expansion, thresholds, aggregation, and performance tradeoffs remain open until benchmarked. SQLite is accepted only for the measured bounded local workload in ADR 0015.

## Cross-Module Contracts

Consumes only domain-defined ports, core; serves API and applications. Contract changes require an impact note before code changes. Read docs/MODULE_MAP.md and linked design docs first.
