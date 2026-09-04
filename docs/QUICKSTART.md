# CEG Quickstart

This guide takes a source checkout from zero to a persisted, contextualized
claim. It uses no network service and no API key.

## 1. Create the local environment

CEG requires Python 3.10 or newer. From the repository root:

~~~bash
python3 scripts/bootstrap.py --venv .venv
~~~

The repository deliberately contains separately owned modules rather than one
published umbrella package. The bootstrap creates .venv and a source-path file
so both from ceg import CEG and specialist imports such as
from context import Context work consistently. It does not download packages.

On Windows, replace .venv/bin/python below with
.venv\Scripts\python.exe.

## 2. Run the first journey

~~~bash
.venv/bin/python examples/01_quickstart.py
~~~

The script creates a temporary SQLite database, submits a claim, adds context
and evidence as immutable revisions, explains the recorded state, closes the
database, and reopens its full history.

Expected interpretation—not exact IDs or timestamps—is:

~~~text
Status: UNVERIFIED
Evidence: 1 supporting, 0 weakening, 0 neutral, 0 unstated
Reopened ... with 3 immutable revisions.
~~~

UNVERIFIED is intentional. A declared supporting direction is not a truth
label, and the workbench does not silently manufacture a validation result.

## 3. Create your own claim

Save this as my_study.py or run the complete tested example linked below:

~~~python
from ceg import CEG

with CEG("my-study.sqlite3", provenance_label="pilot-study") as ceg:
    entity = ceg.create_entity("Intervention A", entity_id="intervention-a")
    claim = ceg.submit_claim(
        subject=entity,
        predicate="changes",
        object="Outcome B",
        claim_id="intervention-a-outcome-b",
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
    print(ceg.query("Intervention A outcome").explain())
~~~

Use the explicit value "unknown" when an axis is known but its value is not.
Do not omit a relevant dimension merely to force comparison.

## 4. Query candidates

~~~python
with CEG("my-study.sqlite3", provenance_label="pilot-study") as ceg:
    result = ceg.query("Intervention A outcome", max_results=5)
    print(result.explain())
~~~

The score is normalized lexical overlap. It supports candidate recall only; it
does not mean probability, semantic equivalence, novelty, or truth.

## 5. Inspect history and provenance

~~~python
latest = ceg.get_claim("intervention-a-outcome-b")
for revision in ceg.claim_history(latest):
    print(revision)
print(ceg.provenance_of(latest).explain())
~~~

Mutating operations return a new immutable revision. If you pass an older
ResearchClaim to a mutation, CEG raises StaleClaimRevisionError and tells you
to call get_claim() first. Passing the string ID always resolves latest.

## 6. Load the teaching fixture

~~~bash
.venv/bin/python examples/03_query_and_retrieve.py
.venv/bin/python examples/05_compare_contexts.py
.venv/bin/python examples/07_run_research_experiment.py
~~~

The fixture at examples/data/contextual_mechanics.json is versioned CC0
synthetic data. It includes duplicates, derivation, missing context, differing
reference frames, approximation, weakening and supporting evidence, copied
sources, and a multi-revision claim.

## Common errors

| Error | Meaning | Next action |
|---|---|---|
| ResearchInputError | Text, bounds, type, or operation input is invalid | Read the message; it includes the accepted shape or bound |
| ClaimNotFoundError | No claim has that identity | Call claims() or submit it |
| ClaimContextMissingError | A comparison/reasoning call needs context | Call add_context() with explicit dimensions |
| StaleClaimRevisionError | A mutation used an older object | Call get_claim() and retry |
| DatasetFormatError | Fixture JSON is missing a required field or reference | Fix the named JSON location/handle |
| WorkbenchClosedError | The context manager already closed | Create a new CEG instance |

All inherit the public core.CoreError taxonomy, so applications can catch a
specific class or the shared base.

## Next

- Follow the [Researcher Handbook](RESEARCHER_HANDBOOK.md) to design and report
  an experiment.
- Follow the [Developer Handbook](DEVELOPER_HANDBOOK.md) to work below the
  facade or contribute a contract change.
- Run every journey listed in [examples/README.md](../examples/README.md).

To verify a contributor checkout with its existing module environments, run:

~~~bash
sh scripts/verify_core_ontology.sh
~~~
