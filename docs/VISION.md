# Vision

## Problem

Fact graphs are excellent exchange structures, but a triple alone does not encode the evidence, assumptions, validity domain, disagreement, or revision history needed for scientific and contested knowledge. RDF is a graph data model, not a complete epistemic theory [W3C-RDF12-2026].

## Current design

CEG represents claims separately from observations and evidence; qualifies them with explicit contexts and models; records arguments, provenance, and non-destructive revisions; and permits multiple epistemic assessments. Consensus, confidence, and truth are separate concepts. The system is modular, storage-independent, and designed for human-auditable reasoning.

## Research hypotheses

- Context compatibility can reduce false contradiction classifications.
- Combining symbolic, probabilistic, and argumentation views is more faithful than forcing all claims into one scalar.
- Versioned provenance and source-dependence analysis can improve evidence audits [W3C-PROV-O-2013; DONG-ETAL-2009].

These require benchmarks; they are not established CEG results.

## Long-term vision

CEG may support research assistants and collective validation. KnowledgeFi is an optional, later incentive layer rewarding demonstrated epistemic improvements. It must be simulated and must never determine truth through wealth or token voting.

See [CEG](CONTEXTUAL_EPISTEMIC_GRAPH.md), [Module Map](MODULE_MAP.md), [Roadmap](ROADMAP.md), and [KnowledgeFi](KNOWLEDGEFI.md).
