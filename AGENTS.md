# CEG Repository Agent Guide

CEG is research infrastructure for contextual, evidence-bearing, versioned claims. Preserve uncertainty, disagreement, provenance, and the separation of epistemic evaluation from economic incentives.

## Before changing a module

Read this file, the nearest local `AGENTS.md`, linked design documents, and the public interfaces of direct dependencies. An agent assigned to one module must not redesign unrelated modules merely to simplify its work.

## Dependency and ownership rules

- Follow the dependency direction in `docs/MODULE_MAP.md`; import only documented upstream modules.
- `core` contains stable value types, not business logic. Domain behavior belongs to its owning module.
- Keep Claim, Evidence, Context, Model, Provenance, and EpistemicState distinct.
- API DTOs and persistence records are not canonical domain objects.
- Retrieval and AI propose candidates; neither determines truth.
- Economics consumes epistemic outcomes; it must never define them.
- Production modules must not import notebooks, experiments, simulations, or benchmark fixtures.

## Research and change discipline

Support substantive theoretical claims with canonical keys from `docs/REFERENCES.md`. Label established results, existing approaches, CEG decisions, hypotheses, heuristics, and open problems distinctly. Record material cross-module decisions in `docs/adr/`. If implementation reveals an architecture assumption to be incorrect, document the conflict before modifying a cross-module contract.

Do not rewrite another module without its contract owner’s review. Preserve immutable source artifacts and append provenance/version events rather than silently mutating history.

## Quality bar

Changes require typed interfaces, tests at the appropriate level, adversarial cases for trust boundaries, documentation updates, and benchmark evidence where a semantic classifier is involved. Unresolved research questions remain explicit; do not guess them into APIs.

Definition of done: scope is respected; public contracts are documented; tests, lint, and type checks pass; provenance and failure semantics are covered; related docs and ADRs are updated; no unrelated module is redesigned.
