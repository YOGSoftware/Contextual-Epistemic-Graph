# Research Roadmap

Dates are intentionally absent. Each phase exits on evidence.

| Phase | Question | Deliverable / benchmark | Dependencies / exit criterion |
|---|---|---|---|
| 0 Ontology | stable primitives/invariants? | schemas, examples, ADRs / validation fixtures | none; terms survive review |
| 1 Local graph | can versions/provenance round-trip? | minimal graph contract / integrity tests | 0; no semantic loss |
| 2 Retrieval | can candidates be recalled? | lexical/semantic/graph adapters / Recall@k | 1; documented tradeoff |
| 3 Context | can differences be aligned? | comparator / context suite | 0–2; false-conflict target |
| 4 Novelty | can categories be separated? | classifier contract / novelty benchmark | 2–3; calibrated abstention |
| 5 Reasoning | which methods compose safely? | adapters/proof traces / entailment+calibration | 1–4; assumptions explicit |
| 6 Evidence | can lineage/dependence be audited? | evidence/provenance flows / copying cases | 1; independent reproduction |
| 7 Validation | do review procedures work? | workflow / honest-noisy-colluding simulation | 4–6; appeals/audits pass |
| 8 Reputation | is reliability domain-specific/calibrated? | event model / sparse-drift suite | 7; uncertainty shown |
| 9 AI | does assistance improve work safely? | bounded tools / citation+injection eval | 2–8; human override works |
| 10 Benchmarks | are contracts reproducible? | versioned benchmark releases | all epistemic phases; baselines |
| 11 KnowledgeFi | do incentives improve quality? | agent simulations | 7–10; beat no-token baseline |
| 12 Testnet | survive bounded adversaries? | economic sandbox/incidents | 11; external review |
| 13 Applications | do users gain value? | scoped clients | stable APIs; user evidence |

No later phase retroactively weakens earlier epistemic invariants.
