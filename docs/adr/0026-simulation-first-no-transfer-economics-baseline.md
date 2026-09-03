# ADR 0026: Simulation-First No-Transfer Economics Baseline

## Status

Accepted for the bounded economics baseline on 2026-09-02.

## Context

Economics consumes epistemic outcomes but must never define them. The available
validation contract produces procedural support, rejection, contestation, or
abstention, not independently resolved truth. The reputation contract likewise
abstains from numeric predictive-reliability scoring until independently
resolved contextual outcomes exist (ADR 0022). Neither boundary supplies a
validated social-value measure, counterfactual impact, budget mandate, asset,
or transfer authority.

Proper scoring rules require suitably defined forecasts and outcomes
[GNEITING-RAFTERY-2007]. Peer-prediction mechanisms require additional
assumptions and retain collusion and alternative-equilibrium problems
[MILLER-ETAL-2005]. Optimizing an unvalidated proxy would invite Goodhart-style
gaming [GOODHART-1984]. A payment rule would therefore invent unresolved
semantics and prematurely couple epistemic infrastructure to KnowledgeFi.

## Decision

The v1 economics contract implements an explicit no-transfer comparison control:

- `ContributionEvent` records one exact submission author and embeds the full
  exact `validation.Outcome`. Context, evidence, reasoning, review distribution,
  dissent, appeal state, uncertainty, version, and provenance remain reachable.
- `MechanismSpec` supports only `NO_TRANSFER_CONTROL`, with a zero budget, no
  asset, an explicit seed, and a bounded event limit.
- `RewardProposal` always returns `ABSTAIN`, no amount, and no asset. Structured
  reasons distinguish procedural-not-truth, unresolved validation, absent
  independent value evidence, and upstream reputation abstention.
- `SimulationResult` deterministically applies the control to unique exact
  contribution identities, preserving input order and reporting zero transfers.
- Every command requires a matching `EconomicsActivity`, exact recorded agent
  revisions, resolvable immediate provenance anchors, distinct activity lineage,
  least-privilege authorization, and method version 1.
- The economics repository port owns append/exact/latest/history semantics. Its
  bounded in-memory reference is non-canonical, accepts equal replay, rejects
  conflicting replay and cross-category identity reuse, and requires monotonic
  revisions. Durable adapters remain owned by `storage`.

Foundational `core` values are used as the repository-wide dependency root.
Business inputs remain limited to `validation`, `reputation`, and `provenance`.
There are no upstream contract changes.

## Benchmark decision

The synthetic CC0 `ceg-economics-no-transfer-control` v1.0.0 corpus covers
procedural support/rejection, contestation, validation abstention, upstream
reputation abstention, unanimous high confidence, coordinated unanimity, and
Sybil unanimity. Contract conformance, abstention, amount emission, runtime,
memory, subgroup results, and known undetected attacks are reported.
Calibration and welfare estimation are not applicable because the fixture has
neither value labels nor numeric reward predictions.

## Alternatives

- Pay a fixed amount for procedural support: rejected because procedure is not
  truth or value and fixed rewards create volume incentives.
- Weight rewards by reviewer confidence, consensus, credentials, reputation, or
  wealth: rejected because none establishes truth, impact, or entitlement.
- Use a token, stake, market, slashing, or treasury rule: deferred because no
  production mechanism, governance mandate, legal analysis, or bounded-value
  testnet is approved.
- Infer information gain or downstream impact: deferred until a versioned,
  contextual, independently resolved value contract and representative data
  exist.
- Implement Sybil/collusion classification here: rejected as an unowned security
  and identity capability; v1 instead exposes the limitation and transfers no
  value.

## Consequences

CEG can now attribute validated events, exercise authorized economics plumbing,
and compare future mechanisms against an auditable no-transfer control without
turning epistemic state into money. The baseline intentionally provides no
incentive compatibility, welfare estimate, fairness claim, attack detection,
payment execution, or production-readiness claim.

## Research basis

CEG design decision informed by proper-scoring requirements
[GNEITING-RAFTERY-2007], peer-prediction limitations [MILLER-ETAL-2005], proxy
gaming [GOODHART-1984], Sybil limits [DOUCEUR-2002], and provenance practice
[W3C-PROV-O-2013].

## Revisit conditions

Add a non-zero mechanism only after an ADR-backed social objective, eligible
event and independent resolution contract, budget/asset authority, appeal and
recovery procedure, representative licensed benchmark, adversarial simulation,
distributional analysis, external economic/security review, and bounded testnet
evidence exist. A new method version must preserve the v1 control and history.
