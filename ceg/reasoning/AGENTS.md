# Reasoning Coordination Agent Guide

## Mission

Own composition of symbolic, probabilistic, and argumentation results without erasing differences.

## Scope

Specify and implement only this responsibility behind small, typed, versioned interfaces.

## Non-Goals

Do not own persistence technology, API transport, unrelated domain policy, validation truth decisions, or economic incentives unless named in the mission.

## Research Questions

Which semantics are stable? When must the module abstain? Which assumptions and benchmark cases expose failure?

## Domain Objects

ReasoningRequest; MethodResult; CompositeAssessment.

## Public Interfaces

Expose commands/queries and immutable results for these objects; carry method/schema versions, provenance references, uncertainty, and explicit errors. Do not commit implementation details before experiments.

## Inputs

Canonical identifiers, versions, errors, and provenance references from core;
versioned values from graph, context, evidence, models, and provenance.

## Outputs

Auditable, versioned results consumed by: novelty, validation.

## Invariants

Preserve identity, context, uncertainty, and provenance; never equate confidence, consensus, credentials, or wealth with truth; unknown is valid.

## Dependencies

Allowed upstream: core foundations, graph, context, evidence, models,
provenance.

## Forbidden Dependencies

No imports from downstream consumers, research, simulations, notebooks, API DTOs, or concrete storage adapters. Epistemic code never imports economics.

## Data / Persistence Requirements

Define ports and semantic records only. Storage is append/version oriented; derived indexes are reproducible and non-canonical.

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

Algorithm/backend choice, thresholds, aggregation, and performance tradeoffs remain open until benchmarked; document rather than guess.

## Cross-Module Contracts

Consumes core foundations plus graph, context, evidence, models, and
provenance; serves novelty and validation. Contract changes require an impact
note before code changes. Read docs/MODULE_MAP.md and linked design docs first.
