# ADR 0002: Claims and Contexts Are Separate, Linked Objects

## Context
Embedding context in free text prevents comparison, reuse, and audit.
## Decision
Claims reference versioned structured contexts; the original expression is retained.
## Alternatives
One context-free proposition or fully denormalized claim copies.
## Consequences
Context comparison becomes explicit; identity/version rules become essential.
## Research basis
CEG design hypothesis; benchmark in `EXAMPLES.md` rather than treating it as established fact.
## Revisit conditions
Round-trip and contradiction benchmarks show irrecoverable meaning loss.
