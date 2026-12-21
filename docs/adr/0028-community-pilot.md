# ADR 0028 — Public contributions and a local KnowledgeFi experiment

## Scope and impact

CEG needs an entry point for students, educators and AI operators. The existing
workbench persists each revision immediately. An application that records a
review or unlock separately could leave partial revisions or spend a balance
twice. The new additive `CEG.atomic` scope opens a fresh workbench under the
existing SQLite adapter transaction. It exposes that same adapter for immutable
application events and closes both views on exit. Existing clients and codecs
keep their contracts. The workbench must also recover serials from nested
identities on restart, since record count alone can reuse provenance IDs.

At the application edge, `ceg.community` composes the workbench, lineage,
evidence, novelty, human validation and storage (ADRs 0015, 0020). A public
packet contains bounded observations and sources. Only a trusted local steward
can bind packets to verified participants and independent groups. All roles,
including AI, can propose evidence. Machine proposals require a named human
sponsor and model version. A fresh panel examines each challenged revision.
Application challenges append evidence, an explicit predecessor and a new
submission. They preserve old reviews and outcomes. They do not change the
meaning of a validation appeal on an unchanged submission.

## Policy decision

Keep the zero-transfer control and the reliability abstention of ADRs 0022 and
0026 intact. Compare them to a separate opt-in classroom experiment with no
asset, money, transfers, governance power or network. A human educator must
supply an independent, sourced assessment of useful work before the pilot
can recognize it. A checked record can document work in a subject. It cannot
substitute for evidence or attest predictive accuracy. Recognition and access
are separate projections so spending never destroys attribution. Current
eligibility is recomputed from history, including open challenges and prior
spending. No validation input comes from these projections.

Policy thresholds are experimental. Volume, vote agreement and source labels
can be gamed [GOODHART-1984] [MILLER-ETAL-2005] [DONG-ETAL-2009]. Independent
identity and affiliation checks remain external assumptions [DOUCEUR-2002].
See [the pilot protocol](../COMMUNITY.md) for rules, failure modes and limits.
Revisit after classroom and adversarial evaluation. Any live entitlement,
financial asset or inference of competence needs separate review and evidence.
