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
  provenance --> economics
  core --> economics
  economics --> governance
  validation --> governance
  reputation --> governance
  provenance --> governance
  core --> governance
  security -. constrains .-> ai
  security -. constrains .-> validation
  security -. constrains .-> economics
  security -. constrains .-> governance
  core --> api
  core --> security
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
| Derivation/belief/argument | AGM, Dung, PGM, PSL | `reasoning/*` | inference, belief state, argument | core, graph, context, evidence, models, provenance | novelty, validation | Math / calibration |
| Novelty | IR + entailment research | `novelty` | candidate comparison, class | core, ontology, context, reasoning, retrieval | validation, AI | Examples / novelty |
| Human review | peer review, peer prediction | `validation` | submission, review, outcome | core, novelty, evidence, provenance, reasoning | reputation, economics, governance | Validation / validation |
| Reliability | calibration/source reliability | `reputation` | domain profile, event | core, provenance, validation | economics, governance | Reputation |
| Lineage | PROV-O | `provenance` | entity, activity, agent links | core | evidence, validation | Knowledge Graph |
| Candidate discovery | IR | `retrieval` | query, candidate, score | core, ontology, graph | novelty, AI | AI Architecture |
| Machine assistance | RAG/secure tool use | `ai` | proposal, citation trace | core, retrieval, novelty, validation | API, human workflows | AI, Security |
| Persistence | ports/adapters | `storage` | records, events, blobs | core, domain ports | API, applications | Database |
| External contracts | HTTP/API practice | `api` | DTO, cursor, error | core; application-service contracts | clients | API |
| Incentives | mechanism design | `economics` | contribution event, mechanism spec, reward proposal, simulation result | core, provenance, validation, reputation | governance, KnowledgeFi research | Economics, KnowledgeFi |
| Protocol decisions | governance research | `governance` | proposal, decision, vote, appeal route, policy version | core, provenance, validation, reputation, economics | protocol operations | Governance / governance |
| Threat controls | security engineering | `security` | threat, control, audit | core values; no feature module | all | Security |

Dependency rule: epistemic modules never import economics or governance. AI outputs are proposals carrying sources and model provenance. Benchmarks are external contracts, not production dependencies.

## Application edge

`ceg.community` consumes the CEG workbench plus core, provenance, evidence,
novelty, validation and storage. It owns packet intake, local assignments,
challenge history and optional classroom projections. No underlying package
imports it. The established economics control remains independent.
See [ADR 0028](adr/0028-community-pilot.md).
