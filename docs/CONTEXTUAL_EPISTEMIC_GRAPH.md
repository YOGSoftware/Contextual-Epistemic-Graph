# Contextual Epistemic Graph

## Core vocabulary

- **Entity:** identified referent or concept.
- **Observation:** immutable record that a measurement or report occurred; not its interpretation.
- **Evidence:** an artifact used for or against a claim, with source and assessment.
- **Claim:** versioned proposition whose content and scope are explicit.
- **Context:** structured interpretation/applicability conditions: time, place, population, jurisdiction, frame, scale, procedure, definitions.
- **Assumption:** premise accepted within an inference or model.
- **Model/Theory:** first-class explanatory structure with assumptions, parameters, predictions, and validity domain.
- **Argument:** premises, conclusion, support/attack relations; formal semantics may follow Dung-style frameworks [DUNG-1995].
- **Source/Agent:** origin and responsible actor, not a proxy for correctness.
- **Epistemic state:** categorical, probabilistic, interval, argument-based, or unresolved assessment.
- **Confidence:** calibrated degree of belief when meaningful, never a universal truth score.
- **Validity domain:** conditions where a model or claim is intended to apply.
- **Provenance:** lineage through entities, activities, and agents, aligned where useful with PROV-O [W3C-PROV-O-2013].

## Contextual claims

A comparison first aligns proposition meaning, context, model, and time. Only then may reasoning classify contradiction, entailment, refinement, or unknown. Missing definitions yield `UNDERSPECIFIED`, not a guessed truth value.

## Specification examples

- Newtonian mechanics approximates relativistic mechanics in suitable low-speed, weak-field regimes; this is a validity-domain relationship, not “Newton is false.”
- “Earth orbits Sun” and a geocentric coordinate description may differ by frame/model; empirical model adequacy is a separate question.
- Wave- and particle-like behavior refers to experimental arrangements and quantum models; CEG stores observations, measurement contexts, and model predictions without reducing quantum theory to classical labels.
- The ideal gas law is an approximation under stated density/intermolecular assumptions.
- Historical claims retain incomplete, dependent, and conflicting sources.
- Legal claims require jurisdiction, authority, effective interval, and version.
- Philosophical claims require definitions and frameworks; religious claims represent attribution to traditions, texts, communities, interpretations, and arguments rather than asserting universal measurement.
- “AI is intelligent” is `UNDERSPECIFIED` until “AI,” “intelligent,” test, and comparison class are supplied.

## Invariants

Evidence is not a claim; observation is not interpretation; context never silently changes; no evidence or claim version is deleted; contradictory views may coexist; a probability is optional; and every derived state identifies inputs, method, version, and time.

See [Graph](KNOWLEDGE_GRAPH.md), [Math](MATH.md), and [Examples](EXAMPLES.md).
