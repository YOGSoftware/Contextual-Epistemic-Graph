# Contextual Epistemic Graph (CEG)

CEG is a research and engineering toolkit for recording claims together with
their context, evidence, provenance, dependencies, immutable revisions, and
explicitly bounded reasoning results. It is built for work where “is this
true?” is too coarse: applicability conditions, source dependence, model
assumptions, uncertainty, and change over time all matter.

The repository contains implemented, tested Python modules plus a thin local
research workbench. It is suitable for reproducible experiments and prototype
applications. It is **not** a truth oracle, production knowledge service,
automated scientific reviewer, or token/economic deployment.

## Start in ten minutes

Python 3.10 or newer is required. From a source checkout:

```bash
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python examples/01_quickstart.py
```

Windows uses `.venv\Scripts\python.exe` for the second command. The bootstrap
is offline and writes only a local virtual environment plus a `.pth` file that
exposes CEG's modular source packages. For contributor tools, use
`python3 scripts/bootstrap.py --venv .venv --dev` (this may contact your package
index).

The public researcher entry point is intentionally small:

```python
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
```

See the complete, tested version in
[`examples/01_quickstart.py`](examples/01_quickstart.py).

## What you can do now

- Create immutable claim and entity records with resolvable provenance.
- Attach structured, ontology-backed context and evidence with copied-source
  lineage.
- Compare contexts without turning a frame mismatch into a contradiction.
- Link exact claim revisions and project them as a graph.
- Retrieve lexical candidates with auditable rankings and explicit limits.
- Run bounded symbolic reasoning over explicitly supplied facts and rules.
- Persist and reopen histories with the SQLite storage adapter and explicit
  safe codec.
- Work directly with lower-level ontology, models, novelty, validation,
  reputation, AI, API, security, economics, and governance contracts.

Every convenience result remains inspectable. Evidence direction is a recorded
declaration, lexical similarity is not truth, consensus is not correctness, and
an entailed result is conditional on its inputs and method.

## Choose your path

- New researcher: [Quickstart](docs/QUICKSTART.md), then the
  [Researcher Handbook](docs/RESEARCHER_HANDBOOK.md).
- Developer or contributor: [Developer Handbook](docs/DEVELOPER_HANDBOOK.md)
  and [module map](docs/MODULE_MAP.md).
- Example-driven exploration: [seven executable journeys](examples/README.md).
- Architecture and epistemic design: [documentation index](docs/README.md).
- Current usability limitations: [UX audit](docs/USER_EXPERIENCE_AUDIT.md).
- Module integration status: [integration audit](docs/audits/MODULE_INTEGRATION_AUDIT.md).

## Architecture at a glance

CEG keeps domain responsibilities narrow. Higher layers compose lower layers;
lower layers do not import higher-level policy.

| Area | Implemented packages | Responsibility |
|---|---|---|
| Foundations | `core`, `ontology`, `provenance`, `context` | identity, versions, vocabulary, lineage, applicability |
| Knowledge records | `evidence`, `models`, `graph`, `storage` | observations, theories, graph structure, durable history |
| Analysis | `reasoning`, `retrieval`, `novelty` | bounded inference, recall, prior-aware novelty |
| Human and machine workflow | `validation`, `reputation`, `ai`, `api`, `security` | review, domain-local signals, proposals, transport contracts, controls |
| Institutional workflow | `economics`, `governance` | no-transfer contribution records and manually ratified decisions |

Economics does not move funds, and governance does not automatically mutate
protocol state. Detailed ownership and dependency rules are in the
[module map](docs/MODULE_MAP.md).

## Repository layout

```text
ceg/             bounded Python packages plus the `ceg.CEG` workbench
docs/            design, API, research, operations, and decision records
examples/        tested end-to-end journeys and a versioned sample dataset
research/        experiment records and research artifacts
benchmarks/      shared benchmark tooling
tests/           cross-module, benchmark, and user-journey tests
scripts/         setup and repository-wide verification
```

## Verify a checkout

The authoritative gate runs all implemented module tests, cross-module tests,
type checks, lint, formatting, and benchmark smoke tests using the repository's
existing development environments:

```bash
sh scripts/verify_core_ontology.sh
```

The command is intentionally explicit and may take several minutes. See
[`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) for its environment assumptions and
the focused user-journey command.

## Status and limits

Current status: **usable for local research with documented limitations**.

- The source tree is modular and does not yet publish one installable umbrella
  distribution; `scripts/bootstrap.py` is the supported checkout setup.
- `ceg.CEG` composes the most common local claim workflow. Specialist model,
  novelty, validation, reputation, AI, economics, and governance research still
  uses their typed lower-level APIs.
- The built-in retrieval method is a deterministic lexical baseline, not
  semantic search. The built-in symbolic path is bounded Horn reasoning, not a
  general theorem prover.
- The included dataset is synthetic and CC0. It tests behavior; it is not
  scientific evidence.
- Production deployment still needs application-specific authentication,
  transport, backup, key management, monitoring, and policy review.

See [open problems](docs/OPEN_PROBLEMS.md), [roadmap](docs/ROADMAP.md), and the
[UX audit](docs/USER_EXPERIENCE_AUDIT.md) before committing production work.

## Contributing and license

Read [`AGENTS.md`](AGENTS.md), the local module `AGENTS.md`, and the
[development guide](docs/DEVELOPMENT.md) before changing a module boundary.
Keep unknown states explicit, preserve exact revisions and provenance, and add
tests at every boundary you change.

CEG is licensed under the [MIT License](LICENSE). Dataset licenses are recorded
separately with each fixture.
