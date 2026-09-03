# ADR 0022: Conservative Procedural Reputation History

## Status

Accepted for the bounded reputation baseline on 2026-08-28.

## Context

Reputation must remain distinct from identity, credentials, expertise,
authority, economic stake, and truth. The available validation contract emits
unanimous procedural support/rejection, contestation, or abstention. It does
not emit independently resolved claim truth. Under ADR 0020, every
non-abstaining review in an accepted v1 outcome necessarily agrees with that
outcome; scoring such agreement as predictive reliability would therefore
produce a structurally inflated and non-discriminating measure.

Proper scoring rules evaluate forecasts when outcomes with the required
semantics exist [GNEITING-RAFTERY-2007]. Peer-prediction approaches address
missing outcomes only under assumptions and retain alternative-equilibrium and
collusion risks [MILLER-ETAL-2005]. Neither basis is available or justified at
this boundary.

## Decision

The v1 reputation contract implements a lossless procedural-history baseline:

- `ReputationEvent` embeds the exact validation `Review` and `Outcome`, exact
  reviewer `AgentRef`, canonical context-vocabulary term identity and version,
  procedural signal, appeal/re-evaluation visibility, method activity,
  provenance, UTC time, and uncertainty.
- Event derivation recognizes `PROCEDURALLY_ALIGNED`,
  `JUSTIFIED_ABSTENTION`, and `UNRESOLVED`. These labels describe the supplied
  procedure, never truth or reviewer accuracy.
- `DomainProfile` preserves a deterministically ordered, non-duplicated event
  history for one exact subject and domain revision. Counts and observation
  windows are derived. The only v1 decay policy is explicit `NONE`; domain
  transfer and hidden time weighting are forbidden.
- `ReliabilityEstimate` is a real versioned output but always `ABSTAIN` for the
  available procedural basis. It emits no numeric value or interval and names
  either `NO_EVENTS` or `NO_INDEPENDENT_RESOLUTION`. Procedural events have zero
  independently informative truth observations.
- Every transition uses a distinct `ReputationActivity`, least-privilege
  authorization, resolvable immediate provenance anchors, and exact recorded
  agent revisions. Activity provenance cannot reuse input provenance.
- The repository port specifies append/exact/latest/history behavior. Its
  bounded in-memory reference accepts equal replay, rejects conflicting replay,
  prevents cross-record identity reuse, enforces monotonic versions, and owns
  no durable technology.

Stable core identity kinds are reused: events, profiles, and estimates are
category-prefix-separated `RESULT` identities, and executions are `ACTIVITY`.
The storage-owned `EVENT` kind is not reused for a domain reputation record.
No upstream contract changes.

## Benchmark decision

The CC0 synthetic `ceg-reputation-procedural-history` v1.0.0 fixture covers
unanimous procedural outcomes, disagreement, abstention, sparse history,
coordinated unanimity, and credential stress. Its conformance metric verifies
lossless classification and mandatory score abstention. Calibration is not
applicable because the corpus deliberately contains neither independent truth
labels nor numeric reliability estimates. Coordinated behavior remains one
explicitly undetected scenario.

## Alternatives

- Score agreement with the validation outcome: rejected because ADR 0020's
  unanimity rule makes the apparent result circular and non-discriminating.
- Weight by confidence or credentials: rejected because neither is observed
  predictive quality and neither defines truth.
- Transfer one global score across domains: rejected because competence and
  evidence histories are context-sensitive.
- Add peer prediction or a synthetic truth resolver: deferred because the
  required assumptions and cross-module semantic contract are absent.
- Guess decay, minimum sample, or aggregation thresholds: rejected because
  those are explicitly open research decisions.
- Accept ontology classes without a version-pinned context binding: deferred;
  the current context contract version-pins definition terms, so v1 returns a
  typed unsupported-semantics failure instead of inventing a class revision.

## Consequences

CEG can now record and reproduce domain-specific reviewer histories without
silently inventing reliability. Downstream validation assignment, governance,
and economics may inspect the explicit procedural records and abstention, but
must not reinterpret them as claim truth or a transferable scalar score.

A future numeric method requires an ADR-backed, independently resolved,
versioned, contextual outcome contract and representative benchmark data.
Adding such a method must preserve the v1 history and use a new method version.

## Research basis

CEG design decision informed by proper-scoring requirements and peer-prediction
limitations [GNEITING-RAFTERY-2007; MILLER-ETAL-2005], with identity/lineage
aligned to the repository's PROV-O contract [W3C-PROV-O-2013].

## Revisit conditions

Revisit scoring, calibration, decay, aggregation, transfer, and sample
thresholds only after the repository owns a contextual independent-resolution
contract and licensed representative fixtures. Never let consensus,
credentials, confidence, wealth, or authority substitute for truth.
