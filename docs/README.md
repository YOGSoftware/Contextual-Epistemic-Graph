# CEG documentation

Use this index by goal. The project has implemented Python modules; documents
that describe future phases are design targets, not claims of current behavior.

## I want to participate

- [Community guide](COMMUNITY.md) and [offline workshop](workshop/index.html)
- [Contributing](../CONTRIBUTING.md), [community expectations](../CODE_OF_CONDUCT.md) and [private reporting](../SECURITY.md)
- [KnowledgeFi classroom pilot, controls and limits](KNOWLEDGEFI.md)

## I want to use CEG

- [Quickstart](QUICKSTART.md) — setup, first claim, query, persistence, errors.
- [Researcher Handbook](RESEARCHER_HANDBOOK.md) — research workflows and how to
  interpret results without overstating them.
- [Developer Handbook](DEVELOPER_HANDBOOK.md) — architecture, extension points,
  tests, type/lint gates, security, and debugging.
- [Executable examples](../examples/README.md) — eight network-free journeys.
- [User Experience Audit](USER_EXPERIENCE_AUDIT.md) — verified acceptance
  journeys, remaining friction, and usability status.

## I want to conduct research

- [Researcher Handbook](RESEARCHER_HANDBOOK.md) → [papers](PAPERS.md) →
  [open problems](OPEN_PROBLEMS.md)
- [Shared benchmarks](../benchmarks/) and [research workspace](../research/)

## I want to implement CEG

- [Developer Handbook](DEVELOPER_HANDBOOK.md) → [module map](MODULE_MAP.md) →
  [development guide](DEVELOPMENT.md)
- Then read the AGENTS.md and IMPLEMENTATION_REPORT.md in the module you own.
- [Development](DEVELOPMENT.md) includes repository-wide verification and contribution
  workflow.
- [API](API.md) — transport-neutral API contract and local workbench surface.
- [Database](DATABASE.md) — storage, codecs, revision history, and migrations.
- [Security](SECURITY.md) — trust boundaries and deployment obligations.
- [AI Architecture](AI_ARCHITECTURE.md) — machine proposals and human gates.
- [Mathematical foundations](MATH.md) and [examples](EXAMPLES.md).

## I want to understand the theory

- [Vision](VISION.md) →
  [Contextual Epistemic Graph](CONTEXTUAL_EPISTEMIC_GRAPH.md) →
  [Knowledge Graph](KNOWLEDGE_GRAPH.md) → [mathematics](MATH.md) →
  [papers](PAPERS.md)

## Research model and institutional designs

- [Contextual Epistemic Graph](CONTEXTUAL_EPISTEMIC_GRAPH.md)
- [Knowledge Graph](KNOWLEDGE_GRAPH.md)
- [Validation](VALIDATION.md), [reputation](REPUTATION.md), and
  [governance](GOVERNANCE.md)
- [Economics](ECONOMICS.md), [KnowledgeFi](KNOWLEDGEFI.md), and
  [tokenomics](TOKENOMICS.md) — proposals and research questions, not deployed
  financial systems.
- [Papers](PAPERS.md) and [references](REFERENCES.md)

## Planning and review

- [Vision](VISION.md), [roadmap](ROADMAP.md), and
  [open problems](OPEN_PROBLEMS.md)
- [Architecture decision records](adr/)
- [Latest module integration audit](audits/MODULE_INTEGRATION_AUDIT.md)

When code and prose disagree, tests and accepted ADRs identify the implemented
contract; file documentation drift as a defect.
