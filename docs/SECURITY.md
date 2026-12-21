# Security Threat Model

The security package implements typed threat/control/evidence records,
exact-revision references, authorization transitions, replay defenses, and
explicit abstention. The storage package implements role authorization and
safe explicit codecs. These are library contracts and tested baselines, not a
claim that a deployment is secure.

The local CEG workbench bounds text, query breadth, fixture size, and reasoning
steps; separates operation provenance; pins claim/source revisions; and uses an
allowlisted durable codec. It does not authenticate users or expose a network
transport. A production application must supply identity, least-privilege
policy, encryption/key management, backups, audit monitoring, privacy/retention
controls, incident response, and transport hardening.

| Class | Asset / attacker / attack | Impact | Detection | Mitigation | Residual risk |
|---|---|---|---|---|---|
| Infrastructure | credentials/data; outsider; injection or secret theft | compromise | audit/anomaly logs | least privilege, validation, encryption, rotation | zero-days/insiders |
| Epistemic | evidence/provenance; contributor; fabrication, citation laundering, copied sources | false confidence | source reachability, hashes, dependence analysis | immutable originals, independent review, provenance [W3C-PROV-O-2013] | sophisticated fraud |
| Economic | rewards; Sybil/colluding validators; fake novelty, bribery, wash activity | fund loss/capture | graph and market anomaly tests | identity cost, random assignment, caps, delays, slashing only with due process [DOUCEUR-2002] | cartel adaptation |
| AI | retrieval/model; hostile source; prompt injection, poisoning, fake citations | unsafe proposals | canaries, citation checks, eval drift | isolate untrusted content, tool allowlists, deterministic checks, human review | novel attacks |
| Governance | protocol/treasury; whale or expert cartel; capture/emergency abuse | illegitimate changes | concentration and conflict reports | scoped powers, timelocks, appeals, transparent provenance | apathy/coercion |

Threat reviews identify trust boundary, asset, attacker capability, abuse case, control owner, evidence, and residual risk. High-risk evidence requires chain-of-custody, malware scanning, rights/privacy review, and non-executable rendering. Redaction creates a traceable tombstone; it does not silently rewrite history.

Security tests include authorization matrices, injection/property tests, malicious files, prompt-injection corpora, provenance tampering, collusion simulations, compromised reviewer accounts, replay/idempotency, backup restoration, and incident drills.

See [AI](AI_ARCHITECTURE.md), [Validation](VALIDATION.md), and [Tokenomics](TOKENOMICS.md).

## Community pilot boundary

The [local steward workflow](COMMUNITY.md) assumes the operator verifies all
actors and groups. Only the data-only packet may cross from a contributor
into the tool. The CLI, journal, timestamps and issuer must remain private
and trusted. This application has no network login or tamper-resistant
external witness. Do not serve its commands directly to participants.
See [attack analysis](KNOWLEDGEFI.md) and [private reporting](../SECURITY.md).
