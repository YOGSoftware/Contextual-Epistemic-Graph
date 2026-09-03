# ADR 0027: Conservative Manual-Ratification Governance Baseline

## Status

Accepted for the bounded governance baseline on 2026-09-03.

## Context

Governance owns protocol, ontology, treasury, and dispute procedures, but the
repository has no ratified quorum, voting, delegation, veto, emergency,
constitutional-amendment, or treasury-execution rule. Validation outcomes are
procedural rather than truth labels (ADR 0020), reputation emits no numeric
predictive reliability without independent resolution (ADR 0022), and
economics currently supplies an explicit no-transfer control (ADR 0026).

Automatically adopting proposals from vote count, credentials, reputation, or
wealth would promote unresolved institutional research into production policy.
Majority token voting must not decide factual truth. A reversible baseline must
therefore preserve deliberation and expose why it cannot execute a decision.

## Decision

Governance v1 implements an explicit manual-ratification boundary:

- `PolicyVersion` records the exact publisher revision, fixes the v1 rule to
  `MANUAL_RATIFICATION`, bounds ballots and timelock metadata, enables appeal
  routing, and forbids automatic execution, truth voting, and treasury execution.
- `Proposal` records one protocol, ontology, treasury, or dispute request and
  embeds exact validation outcomes, reputation estimates, economics records,
  and the active policy when supplied. Ontology proposals require an exact
  ontology target and compatibility migration plan. Treasury proposals require
  an exact economics mechanism/proposal/simulation and still authorize no
  transfer. Disputes require an exact validation outcome.
- `VoteRecord` records one equal, non-transferable preference for an exact
  voter revision. Disclosed financial, personal, role, or delegation conflicts
  remain visible and make that ballot ineligible; they are not deleted.
- `Decision` retains the exact deciding authority, every ballot, deterministic
  counts, input-derived signals, and structured reasons. Every voter revision is
  resolved again at the decision boundary. V1 always emits `DEFERRED`; neither
  unanimity nor wealth, confidence, credentials, validation status, or reputation
  can cause adoption, truth classification, protocol mutation, or transfer.
- `AppealRoute` keeps the prior decision immutable. A supplied validation appeal
  must reference an exact validation outcome embedded in the proposal and is
  routed back to validation; other appeals remain pending governance review.
- Every command uses a separate `GovernanceActivity`, least-privilege injected
  authorization, exact recorded agent revisions, resolvable provenance anchors,
  UTC timestamps, bounded untrusted text/collections, and method version 1.
- The governance repository port defines append/exact/latest/history behavior.
  Its non-canonical in-memory reference accepts equal replay, rejects conflicting
  replay and cross-category identity reuse, enforces monotonic revisions, and
  owns no durable technology.

Existing identity kinds are reused with category-prefixed digests: proposals
use `PROPOSAL`, ballots use `REVIEW`, policies and decisions use `DECISION`,
appeal routes use `RESULT`, and executions use `ACTIVITY`. Reusing a stable ID
across governance record categories is rejected.

Canonical `core` values remain the repository foundation. Business dependencies
are limited to public `provenance`, `validation`, `reputation`, and `economics`
contracts. No upstream public interface changes.

## Benchmark decision

The synthetic CC0 `ceg-governance-manual-ratification` v1.0.0 corpus covers
empty participation, procedural validation, ontology compatibility, no-transfer
treasury input, validation dispute, disclosed conflict, reputation abstention,
coordinated unanimity, and wealth concentration. It measures contract
conformance, deferral, automatic execution, subgroup results, fixed-seed runtime,
memory, and known undetected capture scenarios. Calibration is not applicable
because the baseline emits neither probabilities nor truth labels.

## Alternatives

- Majority or unanimity adoption: deferred because no quorum, electorate,
  minority-protection, or constitutional authority is ratified.
- Token-, credential-, confidence-, or reputation-weighted voting: rejected as
  a truth or baseline governance rule because these are distinct semantics and
  may amplify capture.
- Automatic treasury execution: rejected because ADR 0026 supplies no payment,
  budget, asset, or value authority.
- Governance resolution of epistemic appeals: rejected; exact validation appeals
  return to the validation procedure.
- Silent removal of conflicted ballots: rejected because an auditable record
  must preserve both the ballot and its exclusion reason.

## Consequences

CEG can record and reproduce governance proposals, deliberation, conflicts,
decision deferral, and appeal routing without pretending that an unresolved
institutional mechanism is legitimate or safe. The baseline does not enact
policy, modify ontologies, execute treasury actions, detect collusion/Sybils, or
resolve disputes. Applications still need an independently ratified manual
authority to act outside this contract.

## Research basis

This is a CEG design decision informed by the separation of epistemic and
governance semantics, proxy-gaming concerns [GOODHART-1984], Sybil limits
[DOUCEUR-2002], peer-prediction limitations [MILLER-ETAL-2005], and append-only
lineage practice [W3C-PROV-O-2013].

## Revisit conditions

Introduce an adopting, rejecting, delegating, emergency, or executing method
only through a new ADR and method version after specifying constitutional
authority, electorate/identity, quorum and thresholds, conflict handling,
minority protection, timelock and veto semantics, appeal/recovery, representative
licensed evaluation, capture/collusion/Sybil analysis, external review, and
bounded operational evidence. Preserve v1 histories and never let governance
votes define factual truth.
