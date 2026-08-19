# ADR 0016: Bounded, Decomposable Reasoning Baselines

## Status

Accepted for the initial reasoning milestone on 2026-08-15.

## Context

CEG must represent symbolic, probabilistic, and argument-based assessments
without erasing their incompatible meanings. General theorem proving,
probabilistic model selection, causal inference, and argument-support semantics
remain research problems. The first implementation needs auditable behavior
that preserves exact revisions, contexts, models, evidence dependence,
provenance, uncertainty, and abstention.

## Decision

The reasoning tree exposes four bounded contracts:

1. `symbolic` implements deterministic propositional Horn forward chaining
   under an explicit `LogicProfile`. It reports `ENTAILED`, `CONTRADICTED`,
   `BOTH`, or open-world `UNKNOWN` and emits rule-level `ProofTrace` values.
   `BOTH` records explicit inconsistency without applying classical explosion.
   This is a CEG baseline, not a general logic engine.
2. `probabilistic` implements binary Bayesian updating from caller-specified
   likelihoods under a complete exact-revision `DependenceAssessment`. It
   updates only when independence is established; dependent, incomplete,
   empty, or zero-probability inputs abstain. `CalibrationReport` publishes raw
   Brier, mean forecast, observed frequency, and subgroup summaries without a
   truthfulness or quality threshold [KOLLER-FRIEDMAN-2009;
   GNEITING-RAFTERY-2007].
3. `argumentation` implements Dung grounded extension semantics over exact
   argument/attack revisions [DUNG-1995]. Support edges are preserved but are
   explicitly `ANNOTATIVE`; they do not change Dung acceptability. Mixed
   context revisions are ambiguous and are never silently merged.
4. The `reasoning` coordinator wraps method-specific results and produces
   `COMPLETE` or `PARTIAL` composition. It preserves every original payload;
   it does not vote, average probabilities, translate acceptability into truth,
   or create a consensus scalar.

Every request, profile, activity, and result is immutable and versioned. Every
derived result carries a distinct activity, provenance reference, UTC time,
exact target revision, full context, method, and method version. Derived IDs
bind exact inputs through bounded SHA-256 digests. Existing core identity kinds
(`QUERY`, `RESULT`, `PATH`, `MODEL`, `ACTIVITY`, `ARGUMENT`, and `EDGE`) are
sufficient; no shared taxonomy migration is required.

## Benchmark decision

The synthetic v1 benchmark has 500 cases per repetition, nine repetitions, a
fixed seed, 2,000 bootstrap resamples, expected-case checks, throughput, and
peak traced-memory measurements. All four expected structural case sets scored
1.0. Median times per 500 cases were 18.669 ms symbolic, 11.265 ms
probabilistic, 27.512 ms argumentation, and 11.558 ms coordination on the
recorded machine. These figures establish reproducibility and bounded resource
behavior only; they are not scientific-validity or service-SLO claims. See
`ceg/reasoning/BENCHMARK_REPORT.md`.

## Consequences

Downstream novelty and validation can inspect decomposed, auditable reasoning
results and explicit abstentions. They must not reinterpret `BOTH`, a
probability, or argument acceptability as universal truth. The implementation
imports only documented upstream packages and introduces no upstream API
change or persistence dependency.

## Alternatives

- A single combined confidence score: rejected because the methods have
  different semantics and aggregation assumptions.
- Closed-world failure-as-false: rejected because unknown is valid.
- Updating dependent evidence with equal weights: rejected because it silently
  double-counts apparent corroboration.
- Treating support as part of standard Dung semantics: rejected because that
  requires a separately specified bipolar framework.
- General SMT/OWL/PGM/causal engines in the baseline: deferred until adapters
  and benchmark corpora establish their contracts.

## Revisit conditions

Revisit symbolic profiles when proof-carrying adapters or cross-logic fixtures
exist; probabilistic updating when dependence-aware joint models are specified;
argumentation when benchmarked bipolar/preferred/stable semantics are needed;
and composition only when a justified, decomposable mapping across method
semantics exists. Never make popularity, credentials, wealth, or an uncalibrated
score define truth.
