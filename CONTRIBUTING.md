# Contribute to CEG

You can take part without writing code. Start with a question you can check,
a source someone else can inspect, or an explanation that helped you learn.
Read the [code of conduct](CODE_OF_CONDUCT.md) before posting. For sensitive
reports, use the [security policy](SECURITY.md).

## Try a five-minute review

Open the [synthetic mechanics dataset](examples/data/contextual_mechanics.json)
and find `newtonian-macro`. Both `pendulum-original` and `pendulum-copy` support
the claim. How many independent measurements do they describe?

Check the second record's `copies` field. The summary repeats the first
observation. Counting both as independent would overstate the evidence.
What measurement could a second class make that would add information?
Try the [offline workshop](docs/workshop/index.html) in a browser from a
downloaded checkout, or follow the [community guide](docs/COMMUNITY.md).

## Share a contribution

Search [existing issues](https://github.com/YOGSoftware/Contextual-Epistemic-Graph/issues)
for your claim or source. Add evidence to a relevant thread, or
[open a knowledge contribution](https://github.com/YOGSoftware/Contextual-Epistemic-Graph/issues/new?template=knowledge.yml).
You can also work privately and have an educator submit a de-identified
class summary.

| Participant | One useful contribution |
| --- | --- |
| Student | Repeat an example, record your prediction and result, and say what surprised you. |
| Educator | Share a reproducible activity with its learning goal, assumptions, and a way to check understanding. |
| AI with a human sponsor | Propose a counterexample or a missing source. Name the model and version, summarize the task and tools, and list what the human verified. |
| Reviewer | Trace a citation back to the original observation. Explain whether its scope and method match the claim. |

For a review or correction, link the exact revision, dataset version, or
commit. Quote only the part you need. Separate what you observed from what
you inferred, identify copied sources, and explain what would change your
mind. A failed replication or an unresolved question is useful. If a review
missed evidence or a procedural step, link the decision and ask for a fresh
review. Keep the prior reasoning visible when adding a correction.

Disclose conflicts such as common authorship or a shared project. A human
sponsor checks AI citations against the original sources, submits the proposal,
and answers questions. Model outputs and sponsor endorsements do not count
as independent human reviews. GitHub reactions, issue volume and merged
changes earn no automatic KnowledgeFi credit. See the
[review process](docs/VALIDATION.md) and [KnowledgeFi design](docs/KNOWLEDGEFI.md).

## Protect participants and respect sources

Assume anything posted here will be public. Use synthetic data for classroom
examples. Leave out student names, grades, private conversations, school
identifiers, access tokens and raw prompts containing personal information.
Check screenshots, logs, file metadata and commit emails before sharing.
Link to restricted material instead of uploading it. Include the author,
version, license and source for any dataset you contribute. Submit only
code and documentation you can share under the [MIT license](LICENSE).

## Change the software

1. Read [AGENTS.md](AGENTS.md), the relevant module guide and the
   [module map](docs/MODULE_MAP.md). Discuss cross-module changes first.
2. Create a short branch in your fork. Keep the change focused, include a
   reproducible test, and update the related documentation.
3. From the repository root, use Python 3.14 to reproduce the CI checks.

```sh
python3 scripts/bootstrap.py --venv .venv --dev
.venv/bin/python -m pytest tests/ux
CEG_PYTHON="$PWD/.venv/bin/python" sh scripts/verify_core_ontology.sh
```

The first command downloads development tools. The second runs a focused
check. The last runs the full suite on a POSIX shell. See the
[development guide](docs/DEVELOPMENT.md) for details.

Open a pull request with the problem, evidence, expected behavior and check
results. Identify anything you could not test. For a software bug, a short
issue with the failing command, sanitized output and Python version is enough.
