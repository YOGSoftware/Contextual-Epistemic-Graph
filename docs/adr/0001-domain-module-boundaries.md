# ADR 0001: Domain Modules Follow Epistemic Responsibilities

## Context
The original README mixed conceptual concerns in one proposed package tree.
## Decision
Use the ownership and dependency graph in `MODULE_MAP.md`; split reasoning into symbolic, probabilistic, and argumentation scopes.
## Alternatives
Technical-layer packages or a monolith.
## Consequences
Focused research and implementation; more explicit contracts and adapters.
## Research basis
CEG design decision informed by separation of distinct formalisms [AGM-1985; DUNG-1995; KOLLER-FRIEDMAN-2009].
## Revisit conditions
Benchmarks show unavoidable cycles or cohesive behavior repeatedly crosses the boundary.
