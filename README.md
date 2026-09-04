# Contextual Epistemic Graph (CEG)

CEG is a research framework for recording claims together with the information
needed to understand them. A claim remains linked to its source, the context in
which it applies, the evidence used to assess it, and the revisions made over
time.

This repository provides a working local Python toolkit for studying that
model. The broader goal is to support scientific research, trustworthy AI,
education, and decisions that should remain open to examination.

> **Project status:** CEG is ready for local research and prototype work. It is
> not a production service, an automated judge of truth, or a deployed
> financial network.

## What CEG does

<p align="center">
  <img src="docs/assets/ceg-overview.svg" alt="A source record becomes a contextual claim, which is assessed and then reused while its revision history remains intact." width="100%">
</p>

A source record is stored before anyone interprets it. A claim then states what
the source is taken to mean and where that interpretation applies. Evidence and
review produce an assessment of a specific claim version. When the claim is
revised, the new version extends the record instead of replacing the old one.

This structure allows later users to examine the reasoning behind a conclusion.
They can see which evidence was available, which conditions were assumed, and
which version was reviewed.

## Why CEG is needed

A conventional knowledge graph can express a relationship such as:

~~~text
Newtonian mechanics → predicts → motion
~~~

The statement is correct in many situations, but it does not explain its own
limits. Newtonian mechanics predicts many macroscopic systems very accurately.
It does not provide a universal description of nature. Its suitability depends
on the velocity, scale, gravitational regime, reference frame, and precision
required for the problem.

CEG stores this as a claim with a defined scope. It also keeps observations
separate from the models used to interpret them. If two studies report
different results, a researcher can first compare their conditions and methods.
The disagreement may disappear once the contexts are aligned, or it may remain
as a genuine conflict that requires further work.

CEG therefore does not ask software to declare a timeless truth. It helps a
researcher determine whether a particular claim is supported by the available
record under stated conditions.

## Run the first example

Python 3.10 or newer is required. From the repository root, run:

~~~bash
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python examples/01_quickstart.py
~~~

On Windows, use .venv\Scripts\python.exe for the second command. The bootstrap
works offline and creates a local environment for the modular source packages.

The example creates a claim about Newtonian mechanics. It adds the physical
context in which the claim applies and attaches a synthetic observation as
supporting evidence. It then closes the database, opens it again, and confirms
that all three claim revisions remain available.

The output includes:

~~~text
Status: UNVERIFIED
Evidence: 1 supporting, 0 weakening, 0 neutral, 0 unstated
Reopened ... with 3 immutable revisions.
~~~

UNVERIFIED is intentional. The evidence has been recorded, but no validation
process has established a stronger status. CEG does not manufacture that
judgment.

The complete source is
[examples/01_quickstart.py](examples/01_quickstart.py). The
[Quickstart](docs/QUICKSTART.md) explains how to create your own claim. The
[examples guide](examples/README.md) continues with graph construction,
retrieval, validation, context comparison, provenance inspection, and a
reproducible experiment. None of these examples needs a network service, an
LLM, or an API key.

## Create a claim

The public workbench keeps the first workflow small:

~~~python
from ceg import CEG

with CEG("my-study.sqlite3", provenance_label="pilot-study") as ceg:
    entity = ceg.create_entity("Intervention A", entity_id="intervention-a")
    claim = ceg.submit_claim(
        subject=entity,
        predicate="changes",
        object="Outcome B",
        provenance_note="entered from preregistered pilot",
    )
    claim = ceg.add_context(
        claim,
        {"population": "registered cohort", "time": "week 12"},
        definitions={
            "population": "Participants retained in the registered analysis.",
            "time": "Elapsed time after assignment.",
        },
    )
    ceg.add_evidence(
        claim,
        source="doi:example/synthetic",
        observation="The bounded outcome estimate differed from baseline.",
        direction="support",
    )
    print(ceg.analyze(claim).explain())
~~~

Each modifying operation creates another revision. If a relevant contextual
value is not known, record it as unknown rather than omitting it to make claims
appear comparable.

## Current capabilities

### Claims and context

The core packages create stable entities and immutable claim histories. Context
dimensions use ontology vocabulary, so their meanings can be examined and
compared. Derivations and assessments refer to exact claim versions.

### Evidence and provenance

Evidence records retain their source lineage. Provenance activities show how a
record entered the graph and how it was changed. A direction such as support or
weaken is stored as an accountable assessment rather than treated as a natural
property of the source.

### Retrieval and reasoning

The built-in retrieval method is a deterministic lexical baseline. It finds
candidates and explains the matched terms, but its score is not a probability
or truth value. The reasoning module supports bounded symbolic inference and
retains the premises used to reach a conclusion.

### Storage and workflows

The SQLite adapter preserves revision histories through explicit codecs,
transactions, and migrations. Typed interfaces are also available for models,
novelty, validation, reputation, AI proposals, APIs, security, economics, and
governance. Researchers who need more control can use these packages directly
instead of working through the ceg.CEG facade.

## Intended uses

### Scientific research

CEG can support experiments involving reproducibility, context comparison,
source dependence, and the evolution of claims. A future scholarly application
could keep replications, corrections, and negative results connected to the
work they examine.

### Research-oriented AI

An AI assistant can use the graph to retrieve claims together with their
sources and limitations. It can propose relevant evidence or possible
connections while leaving the basis of its proposal open to inspection. The
current repository provides bounded contracts for this work, not an autonomous
scientific reviewer.

### Education and citizen science

A learning application could use claim dependencies to show how an explanation
is built and what a learner needs to understand first. A citizen-science
project could accept observations from a community while preserving the
conditions under which each observation was collected.

### Engineering and institutional decisions

An engineering application could connect an assurance claim to the test and
operating range that support it. A policy or legal application could retain
the model version, jurisdiction, and source record behind a decision. Each
field must still define its own standards for evidence and review.

## Project rules

An observation and a claim remain different records. This allows another
researcher to reconsider an interpretation without changing the original
source.

Context is examined before a contradiction is asserted. Differences in method,
population, definition, or reference frame may explain why two claims appear
to conflict.

Revision history is append-only. A later version does not erase the version
that earlier evidence, reasoning, or validation examined.

An unknown result is acceptable. Missing evidence and unresolved disagreement
should be visible instead of being forced into a positive or negative verdict.

Retrieval systems and AI tools can propose candidates. They do not determine
truth. Economic and governance systems may respond to validated events, but
they cannot change the epistemic state of a claim.

## Module structure

Higher-level workflows depend on the lower-level contracts. The foundational
packages do not import policy from later modules.

| Layer | Packages | Purpose |
|---|---|---|
| Foundations | core, ontology, provenance, context | Define identity, versions, vocabulary, source history, and applicability |
| Knowledge records | evidence, models, graph, storage | Represent observations, theories, graph relationships, and durable history |
| Analysis | reasoning, retrieval, novelty | Perform bounded inference, candidate recall, and prior-aware novelty analysis |
| Review and access | validation, reputation, ai, api, security | Support review procedures, domain-specific reputation, machine proposals, transport, and access control |
| Institutional experiments | economics, governance | Record non-transferable contributions and manually ratified decisions |

The [module map](docs/MODULE_MAP.md) describes ownership, dependency direction,
and public interfaces.

~~~text
ceg/             Python packages and the ceg.CEG workbench
docs/            design documents, API contracts, and decision records
examples/        executable research workflows and synthetic data
research/        experiment records and research artifacts
benchmarks/      shared benchmark tools
tests/           module, integration, benchmark, and user-journey tests
scripts/         setup and repository verification
~~~

## KnowledgeFi

KnowledgeFi is a later research layer. It asks whether a knowledge economy
could support work that improves collective understanding. That work may be a
new discovery, but it may also be a replication, a correction, a negative
result, or an explanation that helps others reuse existing knowledge.

The repository does not define a production reward formula. Metrics such as
novelty or uncertainty reduction create incentives and can be manipulated.
Any proposed mechanism must account for attribution, source dependence,
delayed outcomes, collusion, Sybil attacks, and unequal access.

CEG works without KnowledgeFi. Economic experiments must first be compared with
grants and other no-token approaches. They must also survive simulation,
adversarial testing, and external review before a bounded testnet is
considered. The design is discussed in
[KnowledgeFi](docs/KNOWLEDGEFI.md), [economics](docs/ECONOMICS.md),
[tokenomics](docs/TOKENOMICS.md), and [governance](docs/GOVERNANCE.md).

## Development direction

The current work focuses on a reliable local research platform. The next
research problems concern semantic retrieval, calibrated novelty, uncertainty,
evidence dependence, comparative benchmarks, and adapters for specific
scholarly fields.

Collaborative graphs and production services require further usability
evidence, operational security, and external review. Economic experiments
belong after those epistemic foundations have been tested under adversarial
conditions. The [research roadmap](docs/ROADMAP.md) defines the complete
sequence and the evidence required to leave each phase.

## Documentation

| Goal | Document |
|---|---|
| Run a first experiment | [Quickstart](docs/QUICKSTART.md) |
| Plan and report a study | [Researcher Handbook](docs/RESEARCHER_HANDBOOK.md) |
| Develop or extend the code | [Developer Handbook](docs/DEVELOPER_HANDBOOK.md) |
| Understand package boundaries | [Module map](docs/MODULE_MAP.md) |
| Study the theoretical design | [Vision](docs/VISION.md) and [CEG design](docs/CONTEXTUAL_EPISTEMIC_GRAPH.md) |
| Inspect API and persistence contracts | [API guide](docs/API.md) and [database contract](docs/DATABASE.md) |
| Review known limitations | [UX audit](docs/USER_EXPERIENCE_AUDIT.md) and [open problems](docs/OPEN_PROBLEMS.md) |
| Check integration status | [Module integration audit](docs/audits/MODULE_INTEGRATION_AUDIT.md) |
| Browse every document | [Documentation index](docs/README.md) |

## Verification

Contributors can run all module tests, integration tests, type checks, lint,
formatting checks, and benchmark smoke tests with:

~~~bash
sh scripts/verify_core_ontology.sh
~~~

The modular environments are checked separately, so the command can take
several minutes. The [development guide](docs/DEVELOPMENT.md) provides focused
commands and explains the environment.

## Current limitations

The source tree is not published as one installable umbrella package.
scripts/bootstrap.py is the supported setup for a source checkout. Retrieval is
lexical rather than semantic, and symbolic reasoning is a bounded Horn system
rather than a general theorem prover. The included dataset is synthetic and is
provided to demonstrate behavior, not as scientific evidence.

A production deployment also needs application-specific authentication,
transport security, backups, key management, monitoring, and policy review.

## Contributing

Useful contributions include code, benchmark corpora, counterexamples, domain
reviews, and reports of failed experiments. A result showing that a CEG
abstraction must be narrowed is as valuable as a result showing that it works.

Before changing a module boundary, read [AGENTS.md](AGENTS.md), the local module
AGENTS.md, and the [development guide](docs/DEVELOPMENT.md). Preserve exact
revisions, provenance, and unknown states. Add tests for every affected
boundary.

CEG is licensed under the [MIT License](LICENSE). Dataset licenses are recorded
with their fixtures.
