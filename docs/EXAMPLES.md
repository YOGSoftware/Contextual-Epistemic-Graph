# Executable Design Examples

Each row is a future fixture; all evidence includes provenance.

| Case / input | Context and evidence | Expected representation/classification | Why / owners |
|---|---|---|---|
| exact duplicate | same proposition/context/source | link `duplicates`; no new claim reward | identity; novelty |
| semantic paraphrase | “lion inhabits Africa” vs equivalent scoped wording | `PARAPHRASE`, retain expressions | meaning equivalent; retrieval+novelty |
| lemma | candidate entailed by accepted premises under same logic | `LEMMA`, derivation edge | not discovery; symbolic |
| new theorem/proof | new proposition or independent derivation | theorem claim + proof evidence; `NOVEL_CLAIM` or `NEW_PROOF` | separate claim/evidence |
| context refinement | drug works → subgroup/dose/time claim | `REFINEMENT`/`NEW_CONTEXT` | narrower applicability; context |
| true contradiction | `C` and `¬C`, aligned meaning/context/time | `CONTRADICTION` | logical incompatibility; reasoning |
| apparent contradiction | same words, different reference frame | `CONTEXT_MISMATCH` | not jointly scoped; context |
| scale/approximation | Newtonian vs relativistic prediction | `APPROXIMATES` with validity domain | model relationship |
| temporal change | office holder differs across dates | compatible versioned claims | temporal contexts |
| historical uncertainty | dependent chronicles disagree | competing claims, dependence links, unresolved states | no deletion; evidence |
| legal jurisdiction | conduct legal in A, illegal in B | compatible jurisdictional claims | context |
| religious/philosophical | framework-attributed metaphysical position | attributed argument network, not universal scalar | framework/definitions |
| competing models | same observations, different predictions | model nodes, likelihood/argument assessments | models+reasoning |
| failed replication | original positive, independent null result | new evidence weakens; recompute versioned assessment | evidence+validation |
| copied vs independent evidence | three reports copy one source vs three independent methods | dependence graph vs independent support | avoid double count [DONG-ETAL-2009] |
| fabricated evidence | forged paper/metadata | quarantined artifact, rejected validation, audit event | security+provenance |

Fixture fields: input claims, structured contexts, evidence/source graph, expected nodes/edges, allowed classifications, rationale, owners, and uncertainty. Unknown is a valid expected result.
