# ADR 0023: Auditable AI Proposal Boundary

Date: 2026-08-30

Status: Accepted

## Context

AI_ARCHITECTURE.md requires machine assistance to remain a proposal with
sources, pinned model/tool versions, provenance, uncertainty, deterministic
checks, and human review. Retrieval finds candidates but does not establish
citation entailment or truth. Novelty and validation own their respective
classifications and procedural decisions.

A bare `novelty.NoveltyAssessment` can name a claim revision without embedding
the proposed claim's complete context when no pairwise comparison exists.
Allowing AI to reconstruct that context from an ID would permit silent scope
drift.

Raw prompts and provider output may contain secrets, personal data, prompt
injection, or hostile content. Persisting them in activity logs by default
would expand the leakage and injection surface. A bounded proposal still needs
reviewable content when it reaches the human workflow.

## Decision

CEG adopts a bounded pre-release AI v1 boundary:

1. `ModelRun` pins the exact task, proposed candidate, retrieval ranking,
   actor, model/model version, method version, schema version, prompt/output
   digests, tool versions, run status, provenance, and uncertainty. It never
   stores the raw prompt or raw output.
2. `build_proposal` requires the exact `novelty.Candidate` alongside a
   `NoveltyAssessment`, validation `Submission`, or validation `Outcome`.
   Candidate/task consistency is checked so the complete context is preserved
   without changing an upstream interface.
3. `CitationTrace` may state only that an exact version-pinned retrieval
   candidate is reachable in the supplied ranking and bound to the model output
   digest. It does not assert entailment, support, authority, or truth.
4. `SafetyFinding` records a versioned detector/tool observation with explicit
   source, category, severity, method, provenance, and uncertainty. Absence of
   findings never certifies safety.
5. A completed cited output with no blocking finding becomes only
   `PENDING_HUMAN_REVIEW`. Uncited or non-completed output becomes
   `ABSTAINED`. Any blocking finding makes the proposal `BLOCKED` and withholds
   its content. No state is a validation or truth decision.
6. Proposal construction is authorization-gated, recursively resolves every
   nested `ProvenanceRef`, bounds untrusted text and collections, rejects
   fabricated/replayed citation and safety records, and uses separate result
   provenance.
7. Production `ai` imports only shared `core` plus `retrieval`, `novelty`, and
   `validation`. Model providers, safety scanners, persistence adapters, APIs,
   and human-review UIs remain injected consumers/adapters.
8. The module owns an append/history repository port and a bounded in-memory
   conformance implementation. Durable technology remains owned by `storage`.

## Research posture

The citation-gated workflow is a CEG design decision, not evidence that model
output is correct or safe. Citation entailment, semantic faithfulness,
calibration, detector coverage, model/provider choice, thresholds, and
human-override policy remain open benchmark questions.

## Consequences

- Context, task state, retrieval sources, model/tool identity, uncertainty,
  and provenance remain inspectable without promoting machine text to truth.
- Applications must retain raw prompts and blocked/uncited provider output, if
  legally and operationally necessary, in a separately authorized and redacted
  audit system. `ModelRun` stores hashes; `AIProposal` stores only bounded,
  control-free content that passed the v1 citation/safety gate.
- A safety adapter must create explicit findings; the baseline does not claim
  comprehensive prompt-injection or privacy detection.
- Human-review consumers can distinguish review-ready, abstaining, and blocked
  values without interpreting confidence scores.
- Supporting another task module requires an explicit union/interface change
  and impact review.

## Alternatives rejected

- Treating retrieved candidates as supporting citations was rejected because
  recall/reachability does not establish entailment.
- Storing raw prompts in `ModelRun` was rejected because it creates avoidable
  leakage and prompt-injection persistence risk.
- Returning generated text when citations are absent or a blocking finding is
  present was rejected because it launders unsupported or unsafe content.
- Importing concrete model, storage, API, or security backends was rejected as
  a dependency and ownership violation.
