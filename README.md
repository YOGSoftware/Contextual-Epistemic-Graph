# Contextual Epistemic Graph

> **Project status:** specification and research architecture only. No production CEG implementation exists yet. Start with [docs/README.md](docs/README.md), [docs/MODULE_MAP.md](docs/MODULE_MAP.md), and [AGENTS.md](AGENTS.md).

> **An open-source research and engineering framework for representing claims, evidence, context, models, uncertainty, and human verification in one evolving knowledge graph.**

Contextual Epistemic Graph, or **CEG**, is a research-oriented knowledge infrastructure for representing not only **what is claimed**, but also:

* under what conditions the claim holds,
* what evidence supports or contradicts it,
* which assumptions it depends on,
* which model or theory gives it meaning,
* how confident we should be,
* how alternative explanations relate,
* and how human or machine reasoning changes that belief over time.

CEG is designed as both:

1. a **research platform** for studying contextual truth, probabilistic reasoning, scientific knowledge evolution, and decentralized epistemic governance; and
2. a **developer framework** for building knowledge systems, research assistants, education tools, RAG systems, scientific discovery platforms, and eventually economic mechanisms such as KnowledgeFi.

---

# 1. Motivation

Conventional knowledge graphs often represent information as triples:

```text
Subject → Predicate → Object
```

For example:

```text
Earth → orbits → Sun
```

This representation is useful but insufficient for many real knowledge problems.

Consider:

```text
Newtonian mechanics is correct.
```

Is this true?

The answer depends on context.

Newtonian mechanics works extremely well for many macroscopic systems at low velocities and weak gravitational fields, but it is not a universal description of nature.

Similarly:

```text
Earth orbits the Sun.
Sun orbits the Earth.
```

These statements appear contradictory until reference frames and modeling choices are specified.

CEG therefore replaces:

```text
Is this statement true?
```

with:

```text
Under what context,
assumptions,
model,
evidence,
and level of approximation
is this claim justified?
```

---

# 2. Research Vision

CEG treats knowledge as an evolving network of epistemic objects.

```text
Observation
    ↓
Evidence
    ↓
Claim
    ↓
Context
    ↓
Model / Theory
    ↓
Reasoning
    ↓
Belief State
```

The graph records not only conclusions but also the paths by which those conclusions are reached.

This makes CEG useful for research in:

* knowledge representation,
* probabilistic graphical models,
* epistemology,
* scientific reasoning,
* belief revision,
* causal inference,
* neuro-symbolic AI,
* graph reasoning,
* RAG,
* formal verification,
* mechanism design,
* reputation systems,
* decentralized science,
* and human–AI collaboration.

---

# 3. Project Goals

The project is organized around four goals.

## Goal A — Represent Contextual Knowledge

A claim should include its applicable context.

```yaml
claim:
  id: claim:newton-01
  subject: physical_system
  predicate: obeys
  object: newtonian_mechanics

context:
  velocity_regime: "v << c"
  gravity_regime: "weak field"
  scale: macroscopic
```

---

## Goal B — Represent Why We Believe Something

Every claim should be traceable through:

```text
Claim
 ├── Evidence
 ├── Source
 ├── Observation
 ├── Argument
 ├── Assumption
 └── Model
```

---

## Goal C — Support Machine Reasoning

CEG should eventually support:

```text
context matching
logical implication
probabilistic updating
contradiction analysis
belief propagation
model comparison
novelty detection
causal reasoning
```

---

## Goal D — Support Human Verification

Human expertise remains part of the system.

```text
Submission
    ↓
Machine screening
    ↓
Validator selection
    ↓
Independent review
    ↓
Dispute / consensus
    ↓
Graph update
```

---

# 4. Repository Philosophy

CEG should not become one large monolithic application.

The project is divided into independent modules so researchers can study individual problems while developers can implement components separately.

```text
ceg/
│
├── core/
├── ontology/
├── graph/
├── context/
├── evidence/
├── reasoning/
├── probability/
├── novelty/
├── validation/
├── reputation/
├── provenance/
├── retrieval/
├── agents/
├── economics/
├── api/
├── applications/
├── experiments/
└── benchmarks/
```

Each module should expose clear interfaces and be testable independently.

---

# 5. Core Data Model

The minimal CEG implementation contains eight primary objects.

```text
Entity
Observation
Evidence
Claim
Context
Model
Argument
Agent
```

---

## 5.1 Entity

An identifiable object or concept.

Examples:

```text
Earth
Sun
Electron
Newtonian Mechanics
Inflation
Cancer
Prime Number
Company
Person
Historical Event
```

Minimal representation:

```yaml
entity:
  id: entity:earth
  type: astronomical_body
  label: Earth
```

---

## 5.2 Observation

A record of something observed or measured.

Examples:

```text
sensor measurement
experiment output
photograph
survey
document
astronomical measurement
clinical result
```

Observations should be immutable whenever possible.

```yaml
observation:
  id: obs:001
  type: telescope_measurement
  timestamp: 2026-01-01
  source: observatory:A
```

---

## 5.3 Evidence

Evidence links observations or sources to claims.

```text
Observation
    ↓
Evidence
    ↓ supports
Claim
```

Example:

```yaml
evidence:
  id: evidence:001
  source: obs:001
  relation: supports
  target: claim:001
```

Evidence relationships may include:

```text
supports
contradicts
weakens
replicates
qualifies
```

---

# 6. Claims

A claim is a proposition that can be evaluated.

```yaml
claim:
  id: claim:001
  subject: entity:earth
  predicate: orbits
  object: entity:sun
```

Claims should not directly contain a simple Boolean truth value.

Instead they reference:

```text
context
evidence
confidence
epistemic state
model
dependencies
```

---

# 7. Context

Context is one of the most important concepts in CEG.

A context describes conditions under which a claim should be interpreted.

```yaml
context:
  id: context:heliocentric

  reference_frame: heliocentric
  temporal_scope: present
  spatial_scale: solar_system
  model: classical_mechanics
```

Possible context dimensions include:

```text
reference frame
time
location
scale
jurisdiction
culture
experimental setup
measurement process
model
definitions
assumptions
precision requirement
```

---

# 8. Models and Theories

Models are first-class graph objects.

```text
Model
 ├── assumptions
 ├── definitions
 ├── equations
 ├── predictions
 ├── observations
 ├── validity domain
 ├── failure domain
 └── related models
```

Example:

```yaml
model:
  id: model:newtonian-mechanics

  assumptions:
    - classical_space_time
    - low_relative_velocity

  validity:
    velocity: "v << c"

  relations:
    - type: approximation_of
      target: model:relativity
```

This makes it possible to represent scientific progress without erasing earlier models.

---

# 9. Epistemic States

CEG separates confidence from epistemic classification.

A claim may have states such as:

| State              | Meaning                                     |
| ------------------ | ------------------------------------------- |
| `ESTABLISHED`      | Strongly supported                          |
| `CONDITIONAL`      | Valid under specified conditions            |
| `APPROXIMATE`      | Accurate within a known tolerance           |
| `CONTESTED`        | Significant disagreement exists             |
| `COMPETING_MODELS` | Multiple explanations remain viable         |
| `UNDERSPECIFIED`   | Required definitions or context are missing |
| `UNVERIFIED`       | Not enough evidence yet                     |
| `UNVERIFIABLE`     | Currently impossible to test                |
| `SUBJECTIVE`       | Depends on individual perspective           |
| `NORMATIVE`        | Concerns values or prescriptions            |

---

# 10. Graph Relationships

CEG uses a richer relation vocabulary than standard factual graphs.

Core relationships include:

```text
supports
contradicts
depends_on
derived_from

implies
approximately_implies

generalizes
special_case_of
refines
extends

equivalent_to
equivalent_under
transforms_to

uses_model
requires_context

replicates
weakens
strengthens

duplicates
supersedes
```

These relations should themselves contain provenance and confidence.

---

# 11. Corner Case: Newton vs Relativity

CEG should not represent:

```text
Newton = false
Relativity = true
```

Instead:

```text
General Relativity
        │
        │ limiting approximation
        ▼
Newtonian Mechanics
```

Newtonian mechanics has a validity region.

```text
low velocity
weak gravitational fields
macroscopic systems
```

The relationship is therefore:

```text
Newtonian Mechanics
    APPROXIMATES
General Relativity
```

under a specific context.

---

# 12. Corner Case: Apparent Contradiction

Consider:

```text
Earth orbits Sun
Sun orbits Earth
```

CEG first compares context.

```text
Claim A
context = heliocentric

Claim B
context = geocentric
```

If coordinate transformations explain the difference, the graph may classify the relationship as:

```text
equivalent_under(reference_frame_transform)
```

rather than:

```text
contradicts
```

---

# 13. Corner Case: Wave–Particle Duality

Instead of:

```text
Electron is a particle
        CONTRADICTS
Electron is a wave
```

CEG represents different observational contexts.

```text
Electron
  │
  ├── Context: interference experiment
  │       └── wave-like behavior
  │
  └── Context: localized detection
          └── particle-like behavior
```

The higher-level model explains why both observations arise.

---

# 14. Corner Case: Mathematics

Mathematical claims require different epistemic treatment.

Example:

```text
Theorem T
```

may depend on:

```text
Definitions
    ↓
Axioms
    ↓
Lemmas
    ↓
Proof
    ↓
Theorem
```

Novelty detection must therefore distinguish:

```text
new theorem

new proof

derived lemma

equivalent theorem

reformulation
```

Possible integration targets include formal proof assistants.

---

# 15. Corner Case: Philosophy and Religion

CEG should not reduce all claims to empirical probability.

For example:

```text
Free will exists.
```

may depend on philosophical definitions and frameworks.

CEG can represent:

```text
Position
 ├── Framework
 ├── Definitions
 ├── Arguments
 ├── Counterarguments
 └── Historical Sources
```

Religious claims can similarly be represented relative to traditions, texts, interpretations, and theological systems.

The goal is to represent the structure of disagreement rather than force artificial consensus.

---

# 16. Corner Case: Semantic Disagreement

Consider:

```text
AI is intelligent.
```

The system should detect that `intelligent` is underspecified.

```text
Intelligence
 ├── reasoning
 ├── learning
 ├── autonomy
 ├── creativity
 ├── consciousness
 └── adaptation
```

The graph may classify the original statement as:

```text
UNDERSPECIFIED
```

until the relevant definition is selected.

---

# 17. Research Module: Novelty Detection

A central research question is:

> **Is a submitted claim genuinely new?**

The novelty pipeline can be modularized as:

```text
Claim
 ↓
Lexical Matching
 ↓
Embedding Similarity
 ↓
Entity Alignment
 ↓
Logical Entailment
 ↓
Graph Reachability
 ↓
Context Comparison
 ↓
Evidence Comparison
 ↓
Novelty Classification
```

Possible outputs:

```text
DUPLICATE
PARAPHRASE
LEMMA
DERIVED
REFINEMENT
NEW_CONTEXT
CONTEXT_EXPANSION
BRIDGE
CONTRADICTION
NEW_CLAIM
```

---

# 18. Research Module: Probabilistic Reasoning

A simple starting model is:

```text
Prior
  +
Evidence
  ↓
Posterior
```

For claim (C) and evidence (E):

[
P(C \mid E)
===========

\frac{P(E \mid C)P(C)}
{P(E)}
]

But CEG should eventually support richer uncertainty models.

Potential research directions:

```text
Bayesian networks
factor graphs
belief propagation
Dempster–Shafer theory
probabilistic soft logic
Markov logic networks
Bayesian model comparison
```

---

# 19. Research Module: Belief Propagation

Suppose:

```text
Evidence E
    ↓
Claim A
    ↓
Claim B
    ↓
Theory T
```

If evidence supporting `A` weakens, the confidence of downstream claims may need updating.

A propagation engine should therefore track:

```text
dependency strength
edge semantics
conditional probability
context compatibility
evidence independence
```

---

# 20. Research Module: Contradiction Resolution

When claims disagree:

```text
A ↔ B
```

the contradiction module should test possible explanations.

```text
Different context?
Different time?
Different reference frame?
Different definition?
Different scale?
Different model?
Different approximation?
Different population?
Different jurisdiction?
```

Only after these checks should the graph classify the pair as a genuine contradiction.

---

# 21. Research Module: Evidence Independence

Five papers do not necessarily represent five independent pieces of evidence.

They may all depend on:

```text
same dataset
same experiment
same institution
same source
same model
same citation chain
```

CEG should therefore construct evidence provenance graphs.

```text
Paper A ─┐
Paper B ─┼─► Dataset X
Paper C ─┘
```

This prevents false confidence caused by duplicated evidence.

---

# 22. Research Module: Human Validation

Validators should be matched to claims according to expertise.

```text
Claim
 ↓
Domain Classification
 ↓
Required Expertise
 ↓
Candidate Validators
 ↓
Conflict-of-Interest Filter
 ↓
Randomized Selection
```

Validators should independently evaluate:

```text
evidence relevance
evidence quality
reasoning validity
context completeness
novelty
confidence
```

---

# 23. Research Module: Reputation

Reputation should be represented as a vector.

```yaml
validator:
  id: user:123

  reputation:
    mathematics: 0.94
    physics: 0.81
    economics: 0.32
```

Possible reputation factors:

```text
validation history
prediction calibration
domain credentials
peer review quality
replication success
long-term correctness
conflict-of-interest history
```

Reputation should not be directly purchasable.

---

# 24. Research Module: Credential Graph

Credentials establish evidence of expertise.

```text
Person
  │
  ├── degree
  ├── publication
  ├── institution
  ├── license
  ├── certification
  └── research contribution
```

Credential verification and reputation should remain separate.

```text
Credential ≠ Correctness
```

Credentials indicate likely expertise.

Historical performance indicates reliability.

---

# 25. Research Module: Provenance

Every important graph update should remain explainable.

```text
Who submitted it?
When?
What evidence was used?
Which model produced the inference?
Which validators reviewed it?
What changed?
Why did confidence change?
```

CEG should therefore use event-based provenance.

```text
ClaimCreated
EvidenceAttached
ContextModified
ValidationSubmitted
ConfidenceUpdated
ClaimSuperseded
```

---

# 26. Developer Architecture

A practical first implementation can use the following architecture.

```text
                ┌──────────────────────┐
                │     Web Client       │
                └──────────┬───────────┘
                           │
                    REST / GraphQL
                           │
                ┌──────────▼───────────┐
                │       API            │
                └──────────┬───────────┘
                           │
        ┌──────────────────┼─────────────────┐
        ▼                  ▼                 ▼
   Claim Service     Evidence Service   Context Service
        │                  │                 │
        └──────────────────┼─────────────────┘
                           ▼
                     Graph Layer
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         Relational      Vector       Graph
          Storage        Search       Engine
              │            │            │
              └────────────┼────────────┘
                           ▼
                    Reasoning Engine
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
          Symbolic     Probabilistic    LLM
          Reasoner       Reasoner      Agents
```

---

# 27. Suggested Initial Stack

For the first working version:

```text
Python
FastAPI
Pydantic
PostgreSQL
SQLAlchemy
NetworkX
pytest
Docker
```

For semantic search:

```text
sentence-transformers
pgvector
```

For symbolic reasoning:

```text
SymPy
Z3
```

Possible later graph systems:

```text
Memgraph
Neo4j
Apache AGE
RDF / OWL stores
```

Do not introduce blockchain infrastructure during the first CEG implementation.

The epistemic system should work independently before adding economic incentives.

---

# 28. Proposed Python Modules

```text
ceg/
│
├── core/
│   ├── entity.py
│   ├── claim.py
│   ├── context.py
│   ├── evidence.py
│   ├── model.py
│   └── argument.py
│
├── graph/
│   ├── store.py
│   ├── traversal.py
│   └── relationships.py
│
├── reasoning/
│   ├── entailment.py
│   ├── contradiction.py
│   ├── context_match.py
│   └── dependency.py
│
├── probability/
│   ├── belief.py
│   ├── update.py
│   └── propagation.py
│
├── novelty/
│   ├── semantic.py
│   ├── logical.py
│   ├── structural.py
│   └── classifier.py
│
├── validation/
│   ├── validators.py
│   ├── assignments.py
│   └── consensus.py
│
├── reputation/
│   ├── expertise.py
│   ├── credentials.py
│   └── scoring.py
│
├── provenance/
│   ├── events.py
│   └── history.py
│
└── retrieval/
    ├── lexical.py
    ├── vector.py
    └── graph.py
```

---

# 29. Minimal API

A first API might provide:

```text
POST   /entities
GET    /entities/{id}

POST   /claims
GET    /claims/{id}
GET    /claims/{id}/evidence
GET    /claims/{id}/dependencies

POST   /evidence
POST   /contexts
POST   /models

POST   /claims/{id}/evidence
POST   /claims/{id}/context

POST   /reason/contradiction
POST   /reason/entailment
POST   /reason/context-match

POST   /novelty/check

POST   /validation/reviews
GET    /validation/queue
```

---

# 30. Research Experiments

Research code should remain separated from production code.

```text
experiments/
│
├── novelty/
├── belief_propagation/
├── contradiction/
├── validator_matching/
├── reputation/
├── graph_reasoning/
└── llm_agents/
```

Every experiment should include:

```text
research question
hypothesis
dataset
method
baseline
metrics
results
limitations
reproduction instructions
```

---

# 31. Benchmarks

CEG should eventually maintain benchmark suites.

## Novelty Benchmark

Given an existing graph and new claim, classify:

```text
duplicate
lemma
refinement
new context
new knowledge
```

## Contradiction Benchmark

Determine whether two statements represent:

```text
true contradiction
context difference
semantic ambiguity
different reference frames
different models
temporal change
```

## Evidence Benchmark

Measure:

```text
source relevance
evidence independence
support strength
provenance correctness
```

## Calibration Benchmark

Compare predicted confidence against later verification outcomes.

---

# 32. Suggested Research Tracks

Researchers do not need to understand the entire system before contributing.

### Track A — Knowledge Representation

Study:

```text
ontology
claims
contexts
models
relationships
```

Implement:

```text
core/
ontology/
graph/
```

### Track B — Probabilistic Reasoning

Study:

```text
Bayesian inference
factor graphs
belief propagation
calibration
```

Implement:

```text
probability/
reasoning/
```

### Track C — NLP and Retrieval

Study:

```text
semantic similarity
information extraction
RAG
entity linking
claim matching
```

Implement:

```text
retrieval/
novelty/
agents/
```

### Track D — Formal Reasoning

Study:

```text
logic
SMT
theorem proving
proof assistants
```

Implement:

```text
reasoning/
formal/
```

### Track E — Human Verification

Study:

```text
peer review
reputation
expert matching
collective intelligence
```

Implement:

```text
validation/
reputation/
credentials/
```

### Track F — Knowledge Economics

Study:

```text
mechanism design
prediction markets
public goods
DeFi
information economics
```

Implement later:

```text
economics/
```

---

# 33. Suggested Reading Path

Researchers can enter the project through different disciplines, but a useful shared foundation is:

### Stage 1 — Knowledge Representation

Study:

* RDF and Semantic Web concepts
* OWL and Description Logics
* ontology engineering
* modern knowledge graphs

Goal:

```text
Understand how structured knowledge is represented.
```

### Stage 2 — Probabilistic Graphical Models

Study:

* Bayesian networks
* Markov random fields
* factor graphs
* belief propagation
* probabilistic inference

A major reference is:

**Daphne Koller and Nir Friedman — Probabilistic Graphical Models**

Goal:

```text
Understand uncertainty over interconnected variables.
```

### Stage 3 — Information Theory

Study:

* entropy,
* mutual information,
* KL divergence,
* information gain,
* Minimum Description Length.

Goal:

```text
Understand how knowledge gain can be quantified.
```

### Stage 4 — Causality

Study:

**Judea Pearl — Causality**

and:

```text
structural causal models
interventions
counterfactuals
causal discovery
```

### Stage 5 — Belief Revision

Study:

```text
AGM belief revision
truth maintenance systems
non-monotonic reasoning
argumentation frameworks
```

### Stage 6 — Neuro-Symbolic AI

Study:

```text
knowledge graph reasoning
probabilistic logic
LLM + symbolic reasoning
graph-based RAG
theorem proving
```

### Stage 7 — Mechanism Design

For KnowledgeFi, study:

```text
game theory
mechanism design
prediction markets
peer prediction
reputation mechanisms
public goods funding
```

---

# 34. KnowledgeFi

KnowledgeFi is intentionally a separate module.

```text
CEG
 │
 │ epistemic infrastructure
 ▼
KnowledgeFi
 │
 │ economic incentives
 ▼
Discovery / Validation / Learning Markets
```

The graph must work without a token.

Only after epistemic mechanisms have been tested should economic incentives be introduced.

---

# 35. KnowledgeFi Research Question

The central economic question is:

> **How can we reward contributions that genuinely improve collective understanding without incentivizing spam, manipulation, artificial controversy, or low-quality claim production?**

Possible contribution classes include:

```text
discovery
validation
replication
refutation
context refinement
theory compression
bridge discovery
curation
teaching
learning
```

---

# 36. Information-Gain Economy

A conceptual reward model is:

[
R =
IG
\times N
\times Q
\times I
\times L
]

where:

```text
IG = information gain
N  = novelty
Q  = evidence quality
I  = graph importance
L  = long-term reliability
```

This is a research hypothesis, not yet a protocol specification.

Economic mechanisms should be extensively simulated before deployment.

---

# 37. Simulation Before Tokenization

Create an agent-based simulator containing:

```text
researchers
learners
validators
experts
malicious users
colluding validators
AI agents
knowledge consumers
```

Measure:

```text
knowledge quality
false information rate
validator concentration
reward concentration
fraud profitability
Sybil profitability
information gain
economic sustainability
```

A real token should not be deployed until these systems are reasonably understood.

---

# 38. Development Roadmap

## Phase 0 — Specification

Deliver:

```text
ontology specification
claim schema
context schema
evidence schema
model schema
relationship ontology
epistemic states
```

Success condition:

> Two independent developers can implement compatible graphs from the specification.

---

## Phase 1 — Core Graph

Implement:

```text
entities
claims
evidence
contexts
models
relationships
provenance
```

No AI.

No blockchain.

No token.

---

## Phase 2 — Search

Add:

```text
entity search
claim search
vector similarity
graph traversal
```

---

## Phase 3 — Novelty

Implement:

```text
duplicate detection
semantic equivalence
graph implication
lemma detection
context comparison
```

---

## Phase 4 — Reasoning

Implement:

```text
context-aware inference
contradiction analysis
dependency tracking
confidence propagation
```

---

## Phase 5 — Research Agent

Add LLM-assisted:

```text
claim extraction
evidence extraction
citation retrieval
contradiction discovery
hypothesis generation
```

LLM outputs must remain traceable to source material.

---

## Phase 6 — Human Validation

Build:

```text
review queues
validator profiles
expert matching
review interface
dispute resolution
```

---

## Phase 7 — Reputation

Implement:

```text
domain expertise
validation history
credential graph
calibration
reputation decay
```

---

## Phase 8 — Benchmarking

Create reproducible benchmark datasets for:

```text
novelty
contradiction
context
evidence
reasoning
validation
```

---

## Phase 9 — KnowledgeFi Simulation

Build economic simulations before deploying contracts.

---

## Phase 10 — Applications

Potential applications:

```text
Scientific Research Assistant
Context-Aware RAG
Knowledge Explorer
Education Platform
Research Validation Platform
Knowledge Prediction Markets
AI Reasoning Infrastructure
```

---

# 39. First MVP

A useful MVP should answer one question well:

> **Given a new claim, can CEG determine what related knowledge already exists and explain whether the claim is duplicate, derived, contradictory, contextual, or potentially novel?**

The MVP therefore only needs:

```text
Claim
Context
Evidence
Graph
Embedding search
Simple reasoning
Explanation
```

Example:

```text
INPUT

"Newtonian mechanics accurately predicts
planetary motion."

↓

RELATED CLAIMS

Newtonian mechanics
General relativity
Mercury perihelion

↓

CONTEXT ANALYSIS

Low velocity: compatible
Weak gravity: compatible
High precision Mercury orbit: limitations detected

↓

RESULT

Classification:
CONDITIONAL

Related model:
Newtonian Mechanics

Broader model:
General Relativity

Known limitation:
Mercury perihelion precession
```

If the system can do this reliably, it already demonstrates the core CEG idea.

---

# 40. Contribution Guidelines

A contribution should ideally improve one clearly defined layer.

For example:

```text
Good PR:

"Implement context compatibility scoring."

Good PR:

"Add duplicate-vs-lemma benchmark dataset."

Good PR:

"Implement provenance tracking for evidence."

Avoid:

"Implement the entire epistemic AI system."
```

Every research-oriented PR should explain:

```text
Problem
Assumptions
Method
Evaluation
Limitations
```

Every engineering PR should include:

```text
Tests
Documentation
API behavior
Failure cases
```

---

# 41. Research Principles

CEG follows several principles.

### Preserve uncertainty

Do not convert uncertainty into artificial certainty.

### Preserve provenance

A conclusion without traceable evidence is incomplete.

### Preserve disagreement

Competing hypotheses should remain visible.

### Separate evidence from interpretation

Measurements are not identical to claims about measurements.

### Separate confidence from consensus

Many people believing something does not necessarily make it correct.

### Separate credentials from correctness

Expertise matters, but experts remain fallible.

### Separate epistemics from economics

Financial incentives must not determine truth.

---

# 42. What Success Looks Like

A mature CEG should be able to answer:

```text
What is currently believed?

Why?

Based on which evidence?

According to which model?

Under what conditions?

How confident are we?

Which assumptions matter?

What contradicts this?

Are those contradictions genuine?

Which alternative models exist?

What evidence would distinguish them?

How has this belief changed?

Who contributed to that change?
```

That is the target capability of the project.

---

# 43. Long-Term Architecture

The longer-term ecosystem may evolve into:

```text
                     Applications
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
      Science          Education           AI
        │                 │                 │
        └─────────────────┼─────────────────┘
                          ▼
                 Contextual Epistemic
                        Graph
                          │
       ┌──────────────────┼──────────────────┐
       ▼                  ▼                  ▼
   Evidence           Reasoning          Models
       │                  │                  │
       └──────────────────┼──────────────────┘
                          ▼
                   Human Validation
                          │
                          ▼
                      KnowledgeFi
                          │
               discovery / learning /
               validation incentives
```

CEG is the epistemic infrastructure.

KnowledgeFi is an optional economic layer.

Applications sit above both.

---

# 44. Project Status

CEG should currently be considered:

```text
RESEARCH / EXPERIMENTAL
```

The project is exploring fundamental questions in:

```text
knowledge representation
uncertainty
reasoning
epistemology
human verification
mechanism design
```

Interfaces and ontologies should be expected to evolve substantially during early development.

---

# 45. Near-Term Priorities

The recommended first research and engineering milestones are:

1. define the minimal CEG ontology;
2. create 50–100 carefully designed corner-case examples;
3. implement the core graph model;
4. build semantic claim retrieval;
5. implement duplicate and lemma detection;
6. build context comparison;
7. implement contradiction classification;
8. create the first benchmark suite;
9. add probabilistic belief updates;
10. only then experiment with reputation and KnowledgeFi.

---

# 46. Example Research Dataset

The repository should include deliberately difficult examples.

```text
examples/
├── physics/
│   ├── newton_relativity.yaml
│   ├── wave_particle.yaml
│   └── reference_frames.yaml
│
├── mathematics/
│   ├── theorem_lemma.yaml
│   └── equivalent_proofs.yaml
│
├── philosophy/
│   ├── free_will.yaml
│   └── consciousness.yaml
│
├── history/
│   ├── conflicting_sources.yaml
│   └── temporal_claims.yaml
│
├── language/
│   ├── ambiguous_terms.yaml
│   └── semantic_equivalence.yaml
│
└── science/
    ├── competing_models.yaml
    └── failed_replication.yaml
```

These examples become both documentation and regression tests.

---

# 47. Open Research Problems

Some of the most important unresolved questions include:

```text
How should contextual truth be formalized?

How should probabilistic beliefs propagate
through heterogeneous graph edges?

How can semantic equivalence be distinguished
from genuine novelty?

How should dependent evidence be discounted?

How should competing models coexist?

How can validator expertise be estimated?

How can human consensus be separated
from epistemic confidence?

How should graph centrality affect
knowledge valuation?

Can information gain be used safely
as an economic reward?

How can malicious knowledge production
remain economically unprofitable?

How should AI-generated claims
be distinguished from AI-discovered knowledge?
```

These are research problems, not implementation details to hide behind APIs.

---

# 48. Invitation

CEG is intended for researchers and developers interested in building infrastructure where knowledge is represented not as a collection of isolated facts, but as an evolving network of:

```text
claims
contexts
evidence
assumptions
models
arguments
uncertainty
provenance
human judgment
```

A useful contribution does not need to solve the entire problem.

It can solve one small part well.

> **The goal is not to build a machine that declares what is true.**

> **The goal is to build infrastructure that makes explicit why something is believed, where it applies, how uncertain it is, what alternatives exist, and what evidence could change that belief.**

That is the foundation of the **Contextual Epistemic Graph**.
