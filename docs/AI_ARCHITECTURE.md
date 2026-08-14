# AI Architecture

AI components may extract claims/arguments, link entities, retrieve evidence, propose semantic matches, generate contradiction/novelty candidates, align ontologies, recommend validators, and summarize research. Outputs are proposals with model/version, prompt/tool provenance, sources, confidence, and uncertainty—not validated claims.

Pipeline: untrusted input → isolation and policy checks → retrieval → model proposal → deterministic/schema validation → citation verification → human/domain workflow → append-only decision. Retrieval finds candidates; task modules classify them. Generated hypotheses remain distinct from sourced evidence.

Safeguards cover hallucination, fabricated citations, prompt injection, poisoned retrieval, source laundering, model drift, privacy leakage, automation bias, and circular AI-generated evidence. Treat retrieved content as data, enforce least privilege, pin model/evaluator versions, retain redacted audit trails, and require independent primary sources for consequential claims.

Evaluation uses task-specific precision/recall, citation entailment and reachability, abstention, calibration, adversarial injection suites, drift tests, subgroup analysis, and human override rates. No single benchmark certifies truthfulness.

See [Validation](VALIDATION.md), [Security](SECURITY.md), and [Database](DATABASE.md).
