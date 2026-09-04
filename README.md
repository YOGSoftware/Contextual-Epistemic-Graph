# Contextual Epistemic Graph (CEG)

CEG begins from a simple observation: knowledge is rarely captured adequately
by an isolated statement. A scientific claim becomes meaningful through the
conditions under which it was studied, the evidence on which it rests, the
model used to interpret that evidence, and the history of criticism and
revision that followed. When those relationships are omitted, a knowledge
system may preserve the words of a claim while losing much of what a researcher
needs in order to evaluate or reuse it.

The Contextual Epistemic Graph is an open-source research project that explores
how these relationships can be represented explicitly. It treats knowledge as
an evolving graph whose elements include observations, claims, evidence,
contexts, models, arguments, provenance records, and immutable revisions. The
purpose is not to make software an arbiter of truth. It is to construct a
record in which the basis and scope of an epistemic judgment can be inspected,
questioned, and revised without erasing its history.

In the long term, such a graph could become shared infrastructure for
scientific communication, research-oriented AI, education, citizen science,
and other fields in which conclusions must remain connected to their sources.
The repository already implements a local research toolkit for studying parts
of this problem, but it should not yet be understood as a production knowledge
service, an automated reviewer, or a deployed economic network.

## The problem CEG addresses

Conventional knowledge graphs are very effective at expressing relationships
such as:

~~~text
Newtonian mechanics → predicts → motion
~~~

For many research questions, however, this representation is too compressed.
Newtonian mechanics predicts motion with remarkable accuracy for a broad class
of macroscopic systems, yet it is not a universal account of nature. Whether a
particular prediction is appropriate depends on such matters as velocity,
scale, gravitational regime, reference frame, and the required precision. A
bare assertion that the theory is either true or false obscures this bounded
validity.

The same difficulty appears when two studies seem to disagree. Their results
may have been obtained from different populations, instruments, definitions,
time periods, or theoretical assumptions. Sometimes those differences explain
the apparent conflict; sometimes they reveal a genuine contradiction. CEG
therefore records the context of a claim before attempting to compare it with
another claim. It also keeps the observation distinct from its interpretation,
so that later researchers can reconsider the reasoning without altering the
source record.

This approach changes the central question. Instead of asking a graph to store
whether a statement is simply true, CEG asks what was claimed, which evidence
bears on it, which assumptions and models were used, where the claim is
expected to apply, and which exact revision was assessed. An unresolved answer
is not treated as a system failure. Uncertainty and disagreement are part of
the knowledge record.

## A possible future for contextual knowledge

Consider how a research result might move through a mature CEG ecosystem. A
research team would publish a claim together with its observations, methods,
applicability conditions, and source lineage. A subsequent replication could
refer to the precise version it examined and report whether its context was
comparable. If another group obtained a different result, the graph would
retain both records while reviewers investigated whether the difference arose
from context, method, model, or a substantive conflict.

As the record developed, later work could refine the original claim, restrict
its domain, expose a hidden dependency, or connect it with evidence from
another discipline. These contributions would not silently overwrite one
another. A reader could follow the sequence of revisions and understand how
the current position emerged.

The same structure could support an AI research assistant, but in a more
accountable role than that of an answer generator. The assistant could locate
relevant evidence, identify possible source dependence, suggest analogous work,
or point out missing controls. Its output would remain a proposal whose inputs
and limitations are visible. A teacher could use the dependency graph to
construct a learning path, while a student could inspect why a conclusion was
presented and where uncertainty remains.

This future also suggests a different way of funding knowledge work. Discovery
is valuable, but so are replication, correction, careful refutation, context
refinement, negative results, and clear explanation. The KnowledgeFi research
direction asks whether these contributions could be recognized and supported
without allowing wealth, popularity, or token ownership to determine what the
graph regards as epistemically justified. That possibility remains a
long-term hypothesis rather than a feature of the current software.

## Research and application directions

### Scientific communication and reproducibility

CEG could help a reader move from a published conclusion to the exact evidence,
method, context, and model on which it depends. Replications could be compared
without assuming that superficially similar experiments are equivalent, and
negative or contradictory results could remain visible instead of disappearing
from the record. The present repository supplies many of the underlying data
contracts, although useful scientific deployments will require
domain-specific workflows and evaluation.

### Research discovery and AI assistance

A contextual graph offers an AI system more than a collection of passages. It
provides explicit claim histories, dependencies, provenance, and applicability
conditions that can be inspected alongside a retrieved answer. This may help
with literature exploration, evidence audits, and the discovery of connections
between fields. CEG currently includes auditable lexical retrieval, bounded
reasoning, and novelty baselines. Reliable semantic discovery and
production-scale AI evaluation remain open research problems.

### Education and public participation

Because a claim can be connected to the concepts and evidence needed to
understand it, the same graph could support adaptive learning paths and
explanations aimed at different levels of expertise. Citizen-science projects
could accept community observations while retaining collection context,
attribution, and review history. These are application prospects rather than
finished products, but they motivate the decision to treat learning,
explanation, and careful observation as meaningful forms of knowledge work.

### Engineering, policy, and institutional memory

Many practical decisions depend on knowing not merely which conclusion was
reached, but which test, operating envelope, model version, jurisdiction, or
source supported it. CEG could be adapted to assurance cases in engineering,
policy analysis, historical research, or legal argument. Such uses cannot
share one universal validation standard; each domain must define what counts
as relevant evidence and responsible review.

Across these applications, the underlying requirement is the same: context,
provenance, uncertainty, and revision history must survive as information moves
from a source to a claim and eventually into a decision.

## What the repository implements today

The repository contains typed Python modules and a small local workbench. They
support reproducible experiments and prototype applications in which a
researcher can:

- create immutable entity and claim records with resolvable provenance;
- attach structured context and evidence without discarding source lineage;
- compare contexts before classifying two claims as contradictory;
- link precise claim revisions and inspect their graph relationships;
- retrieve candidates with an auditable lexical ranking;
- run bounded symbolic reasoning over explicitly supplied facts and rules; and
- persist and reopen revision histories through the SQLite storage adapter and
  explicit safe codecs.

Lower-level interfaces are also available for ontology management, models,
novelty analysis, validation, reputation, AI proposals, API contracts,
security, economics, and governance. These modules deliberately preserve their
boundaries. For example, a retrieval score is not an epistemic verdict,
evidence direction is a recorded assessment rather than an intrinsic property
of a source, and an inferred conclusion remains conditional on its premises and
reasoning method.

## Start with a local example

Python 3.10 or newer is required. From a source checkout, create the local
environment and run the first example:

~~~bash
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python examples/01_quickstart.py
~~~

On Windows, use .venv\Scripts\python.exe for the second command. The standard
bootstrap is offline and writes only the local virtual environment and a path
file that exposes the modular source packages. Adding the --dev option installs
the contributor tools and may contact the configured package index.

The public research interface is intentionally small:

~~~python
from ceg import CEG

with CEG("research.sqlite3", provenance_label="demo") as graph:
    entity = graph.create_entity("Newtonian mechanics", entity_id="newtonian")
    claim = graph.submit_claim(
        subject=entity,
        predicate="predicts motion accurately for",
        object="macroscopic low-velocity systems",
    )
    claim = graph.add_context(
        claim,
        {"scale": "macroscopic", "velocity regime": "low relative to light"},
        definitions={
            "scale": "Characteristic physical size under study.",
            "velocity regime": "Velocity range relative to light speed.",
        },
    )
    print(graph.analyze(claim).explain())
~~~

The complete tested version is available in
[examples/01_quickstart.py](examples/01_quickstart.py). The
[examples guide](examples/README.md) continues through graph construction,
retrieval, validation, context comparison, provenance inspection, and a
reproducible research experiment. None of these examples requires a network
connection, an LLM, or an external service.

## How CEG treats a knowledge record

**Context precedes verdict.** A claim carries the conditions and definitions
needed to interpret it. When claims are compared, differences in reference
frame, population, scale, or method are considered before a contradiction is
asserted.

**Observations and interpretations remain distinct.** A measurement or report
does not become a claim merely because it is stored in the same graph. Models,
evidence directions, arguments, and conclusions retain separate identities so
that the reasoning between them can be examined.

**Revision does not erase history.** Updates append new versions, and
derivations refer to the exact versions they used. This makes it possible to
reconstruct what a researcher or process could have known at a particular
point in time.

**Disagreement is preserved.** Competing claims can coexist while their
contexts and evidence are investigated. CEG does not equate consensus,
confidence, credentials, or economic value with truth, and it permits an
epistemic state to remain unknown.

**Automation remains accountable.** Retrieval and AI components may propose
candidates or analyses, but their outputs remain inspectable and subject to
human or institutionally defined review. Economic components may consume
validated events, but they cannot alter the epistemic state of a claim.

## Architecture

The packages are arranged so that higher-level workflows compose stable
lower-level contracts rather than importing policy back into the foundations.

| Layer | Implemented packages | Responsibility |
|---|---|---|
| Foundations | core, ontology, provenance, context | Identity, versions, vocabulary, lineage, and applicability |
| Knowledge records | evidence, models, graph, storage | Observations, theories, graph structure, and durable history |
| Analysis | reasoning, retrieval, novelty | Bounded inference, candidate recall, and prior-aware novelty |
| Human and machine workflow | validation, reputation, ai, api, security | Review, domain-local signals, proposals, transport contracts, and controls |
| Institutional workflow | economics, governance | Non-transferable contribution records and manually ratified decisions |

The economics module does not transfer funds, and governance decisions do not
automatically mutate protocol state. The [module map](docs/MODULE_MAP.md)
describes ownership, dependency direction, and public boundaries in detail.

~~~text
ceg/             bounded Python packages and the ceg.CEG workbench
docs/            design, API, research, operations, and decision records
examples/        tested research journeys and a versioned sample dataset
research/        experiment records and research artifacts
benchmarks/      shared benchmark tooling
tests/           cross-module, benchmark, and user-journey tests
scripts/         setup and repository-wide verification
~~~

## KnowledgeFi as a research question

The economic part of the project is motivated by the possibility that a
knowledge system might reward improvements to collective understanding rather
than the volume or popularity of published content. A useful contribution
might consist of a new discovery, but it might equally be a successful
replication, a negative result, a correction, a clearer context boundary, a
connection between fields, or an explanation that enables others to learn and
reuse the work.

It is not yet known how these forms of value should be compared. Measures of
novelty, uncertainty reduction, importance, longevity, and downstream use may
all be relevant, but any formula would create incentives that could be gamed.
Attribution, source dependence, delayed outcomes, collusion, Sybil attacks,
feedback loops, and unequal access must therefore be studied before an
economic mechanism can be considered credible.

For this reason, KnowledgeFi is kept outside the epistemic core. Candidate
mechanisms must be compared with grants and other no-token baselines in
simulation, subjected to adversarial review, and tested only in bounded
sandboxes. The relevant design documents are
[KnowledgeFi](docs/KNOWLEDGEFI.md), [economics](docs/ECONOMICS.md),
[tokenomics](docs/TOKENOMICS.md), and [governance](docs/GOVERNANCE.md).

## Development path

CEG follows an evidence-gated roadmap rather than a schedule of feature
promises. The present stage concentrates on a local, auditable research
platform with stable identities, contextual claims, versioned provenance,
durable storage, bounded analysis, and executable workflows. The next research
questions concern stronger semantic retrieval, calibrated novelty and
uncertainty, evidence dependence, comparative benchmarks, and adapters for
particular scholarly domains.

Collaborative applications, federated graphs, operational security, and
production service interfaces belong to a later stage that will require user
evidence and external review. Economic experiments come later still, after the
epistemic foundations have demonstrated that they can withstand adversarial
conditions. No later phase is permitted to weaken provenance, uncertainty, or
the separation between epistemic judgment and incentives. The
[research roadmap](docs/ROADMAP.md) defines the full sequence and its exit
criteria.

## Finding the right documentation

- To try CEG as a researcher, begin with the
  [Quickstart](docs/QUICKSTART.md) and
  [Researcher Handbook](docs/RESEARCHER_HANDBOOK.md).
- To build on the code, read the
  [Developer Handbook](docs/DEVELOPER_HANDBOOK.md), the
  [API guide](docs/API.md), and the
  [database contract](docs/DATABASE.md).
- To understand the theoretical design, continue with the
  [vision](docs/VISION.md), the
  [CEG design document](docs/CONTEXTUAL_EPISTEMIC_GRAPH.md), and the
  [open problems](docs/OPEN_PROBLEMS.md).
- To contribute to a module, consult the [module map](docs/MODULE_MAP.md), the
  [development guide](docs/DEVELOPMENT.md), and the nearest AGENTS.md.
- To assess current maturity, read the
  [UX audit](docs/USER_EXPERIENCE_AUDIT.md) and the latest
  [module integration audit](docs/audits/MODULE_INTEGRATION_AUDIT.md).

The [documentation index](docs/README.md) provides a complete route through the
research, architecture, operations, and decision records.

## Verification and current limits

The repository verification command runs the implemented module tests,
cross-module tests, type checks, lint, formatting checks, and benchmark smoke
tests:

~~~bash
sh scripts/verify_core_ontology.sh
~~~

The command may take several minutes because the modular environments are
checked separately. The [development guide](docs/DEVELOPMENT.md) explains its
assumptions and provides focused commands.

The present implementation is suitable for local research with documented
limitations. It is not distributed as a single installable umbrella package,
so scripts/bootstrap.py is the supported setup for a source checkout. The
ceg.CEG workbench covers the common local claim workflow, while specialist
research continues through the typed lower-level APIs. Built-in retrieval is a
deterministic lexical baseline rather than semantic search, and built-in
symbolic reasoning is bounded Horn reasoning rather than a general theorem
prover. The sample dataset is synthetic and CC0; it demonstrates behavior but
does not constitute scientific evidence.

A production deployment would also require application-specific
authentication, transport security, backups, key management, monitoring, and
policy review. Before planning such work, consult the
[open problems](docs/OPEN_PROBLEMS.md), [roadmap](docs/ROADMAP.md), and
[UX audit](docs/USER_EXPERIENCE_AUDIT.md).

## Contributing and license

Contributors should read [AGENTS.md](AGENTS.md), the local module AGENTS.md, and
the [development guide](docs/DEVELOPMENT.md) before changing a module boundary.
Changes should preserve unknown states, exact revisions, and provenance, and
should include tests for every affected boundary.

CEG is licensed under the [MIT License](LICENSE). Dataset licenses are recorded
separately with each fixture.
