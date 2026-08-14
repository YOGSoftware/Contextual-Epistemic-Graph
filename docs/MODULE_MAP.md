# Module Map

This is the authority for ownership and dependency direction. Interfaces are conceptual until implemented.

```mermaid
flowchart TD
  core --> ontology
  core --> graph
  ontology --> context
  ontology --> evidence
  ontology --> models
  core --> provenance
  graph --> reasoning
  context --> reasoning
  evidence --> reasoning
  models --> reasoning
  provenance --> reasoning
  graph --> retrieval
  ontology --> retrieval
  reasoning --> novelty
  retrieval --> novelty
  novelty --> validation
  evidence --> validation
  provenance --> validation
  validation --> reputation
  retrieval --> ai
  novelty --> ai
  validation --> ai
  core --> storage
  ontology --> storage
  validation --> economics
  reputation --> economics
  economics --> governance
  security -. constrains .-> ai
  security -. constrains .-> validation
  security -. constrains .-> economics
  api --> core
```

`storage` implements ports owned by domain modules; `api` adapts external messages to application contracts. Security is a cross-cutting constraint, not a dependency sink.

| Concept | Research basis | Owner | Primary objects | Direct dependencies | Consumers | Docs / benchmarks |
|---|---|---|---|---|---|---|
| Stable identity/state | value-object discipline | `core` | IDs, versions, epistemic labels | none | all | CEG, development |
| Vocabulary/constraints | RDF, OWL, SHACL | `ontology` | terms, shapes, mappings | core | graph, retrieval | Knowledge Graph |
| Graph structure | RDF/property-graph approaches | `graph` | node, edge, path, subgraph | core, ontology | reasoning, retrieval | Knowledge Graph |
| Applicability | contextual modeling | `context` | context, dimension, compatibility | core, ontology | reasoning, novelty | CEG / context |
| Evidential artifacts | provenance, source dependence | `evidence` | observation, evidence, assessment | core, ontology, provenance | reasoning, validation | Validation / evidence |
| Theories | model comparison | `models` | model, assumption, validity domain | core, ontology, context | reasoning | CEG, Math |
| Derivation/belief/argument | AGM, Dung, PGM, PSL | `reasoning/*` | inference, belief state, argument | graph, context, evidence, models | novelty, validation | Math / calibration |
| Novelty | IR + entailment research | `novelty` | candidate comparison, class | reasoning, retrieval | validation, AI | Examples / novelty |
| Human review | peer review, peer prediction | `validation` | submission, review, outcome | novelty, evidence, provenance | reputation, economics | Validation / validation |
| Reliability | calibration/source reliability | `reputation` | domain profile, event | validation | economics, governance | Reputation |
| Lineage | PROV-O | `provenance` | entity, activity, agent links | core | evidence, validation | Knowledge Graph |
| Candidate discovery | IR | `retrieval` | query, candidate, score | graph, ontology | novelty, AI | AI Architecture |
| Machine assistance | RAG/secure tool use | `ai` | proposal, citation trace | retrieval and task modules | API | AI, Security |
| Persistence | ports/adapters | `storage` | records, events, blobs | domain ports | API | Database |
| External contracts | HTTP/API practice | `api` | DTO, cursor, error | application services | clients | API |
| Incentives | mechanism design | `economics` | contribution, reward proposal | validated outputs | governance | Economics, KnowledgeFi |
| Protocol decisions | governance research | `governance` | proposal, decision, appeal | economics, validation | protocol | Governance |
| Threat controls | security engineering | `security` | threat, control, audit | none | all | Security |

Dependency rule: epistemic modules never import economics or governance. AI outputs are proposals carrying sources and model provenance. Benchmarks are external contracts, not production dependencies.
