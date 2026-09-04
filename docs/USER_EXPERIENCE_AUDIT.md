# User Experience Audit

Date: 2026-09-03

Scope: the repository as encountered by a new researcher, an application
developer, and a first-time contributor. This audit checks actual code and
commands; module implementation reports are supporting context, not evidence by
themselves.

## Overall status

**READY_WITH_LIMITATIONS** for local research, teaching, reproducible fixtures,
and prototype development.

The primary claim workflow now has one discoverable entry point, offline setup,
typed actionable errors, durable revision history, real sample data, executable
journeys, and role-specific documentation. Specialist workflows remain
lower-level and explicit. Production deployment is not ready without an
application-owned authentication, operations, and data-governance layer.

## Initial audit findings

### Researcher path

- The root README described the repository as specification-only even though
  eighteen modules and their integration tests were implemented.
- There was no obvious import or first runnable journey.
- The user had to understand many constructors before recording one claim:
  IdKind, Version, ProvenanceRef, activity provenance, ontology Property,
  Context, Observation, Evidence, SourceLink, graph Node, and storage codec.
- There was no representative dataset and examples/ contained no executable
  Python.
- Lower-level result types were rigorous but had no concise explanation path.

### Developer path

- Each module was independently configured, but there was no root install
  contract. The verification script carried the only complete source path.
- Public APIs existed and were strongly typed, yet discovering the correct
  owner required reading multiple AGENTS.md files and reports.
- Storage setup required correct authorization and an explicit nested codec,
  which is appropriate but too much ceremony for the first local prototype.
- The root documentation did not distinguish implemented behavior from future
  KnowledgeFi/token/economic design.

### Contributor path

- The repository-wide gate was documented and comprehensive.
- Setup remained dependent on pre-existing module virtual environments.
- Generated .DS_Store, bytecode, and cache files were already tracked; the
  repository had no ignore file to prevent new instances.
- There were no user-journey tests to catch documentation or facade regressions.

## Changes made

- Added the ceg.CEG composition facade while retaining lower-level public APIs.
- Added immutable ResearchClaim and ClaimRef workflow values; canonical module
  Context, Evidence, Observation, SourceLink, Graph, Ranking, and reasoning
  results remain intact across the facade.
- Added typed facade errors with a corrective next action.
- Added an offline source-checkout bootstrap and pinned optional contributor
  tools.
- Added an explicit allowlisted durable codec and verified SQLite reopen of
  claim context/evidence/history.
- Added a versioned CC0 synthetic mechanics corpus covering all requested edge
  cases.
- Added seven network-free examples and tests that execute each file.
- Replaced stale root/navigation prose and added quickstart, researcher, and
  developer handbooks.
- Added user-journey, durable round-trip, context, source-dependence, retrieval,
  conditional-reasoning, error, and docs smoke tests.
- Added ignore rules for future local caches/databases. Previously tracked
  artifacts were deliberately not deleted or rewritten.

## Acceptance journeys

| Journey | Entry point | Verification | Result |
|---|---|---|---|
| Clone → setup → first run | scripts/bootstrap.py, 01_quickstart.py | clean temporary venv; no network | PASS |
| Researcher records and revises claim | CEG submit/add context/add evidence | exact three-revision history | PASS |
| Researcher queries candidates | CEG.query | ranking exposes matches and truth limitation | PASS |
| Researcher inspects claim | CEG.analyze | evidence partitions and conservative status | PASS |
| Researcher compares frames | CEG.compare_claim_contexts | context_mismatch, never contradiction | PASS |
| Researcher traces origin | CEG.provenance_of | operation anchor resolves to named root | PASS |
| Researcher runs experiment | 07_run_research_experiment.py | version/license/method/limits emitted as JSON | PASS |
| Developer persists/reopens | CEG(path) | explicit codec restores canonical nested values | PASS |
| New developer installs tools | scripts/bootstrap.py --dev | fresh temporary venv; pinned pytest/mypy/Ruff | PASS |
| Contributor executes docs | tests/ux | every example plus required navigation | PASS |
| Contributor runs full gates | scripts/verify_core_ontology.sh | recorded below | PASS |

## Public API usability assessment

The facade's mutation verbs are direct and return inspectable values. Required
epistemic distinctions are still explicit:

- add_context never invents missing context;
- add_evidence records an asserted direction and source lineage, not truth;
- link_claims pins an exact dependency revision;
- query returns the canonical Ranking and calls its score lexical;
- compare_claim_contexts returns the canonical CompatibilityResult;
- reason requires explicit facts/rules/context and remains conditional;
- analyze does not infer ESTABLISHED from counts or entailment;
- all durable mutations append rather than overwrite.

The lower-level APIs remain the correct interface for model approximation,
probabilistic/argumentation composition, novelty prior selection, validation,
reputation, AI proposals, API transport, security controls, economics, and
governance. Hiding their activities and policies behind one generic method
would be misleading.

## Remaining friction and risks

1. **No published umbrella distribution.** Bootstrap solves checkout use, but
   packaging/versioning all modules for PyPI remains release work.
2. **Facade breadth is intentionally limited.** Specialist workflows require
   direct typed construction and their module documentation.
3. **Reasoning results are session-local in CEG.** Durable multi-method
   composition exists through lower-level contracts but is not a one-call
   facade workflow.
4. **Dataset loading is not one atomic facade transaction.** The document is
   bounded and structurally prevalidated, but an identity collision in a
   non-empty workbench may leave earlier appends. Load teaching fixtures into a
   new workbench; add a transactional ingestion contract before bulk use.
5. **Retrieval is lexical.** It has measured recall limitations and cannot
   replace a semantic retrieval study.
6. **No production service boundary.** The API module is transport-neutral;
   deployments still need concrete transport, authentication, authorization,
   rate limits, backup, monitoring, and key management.
7. **Tracked generated artifacts predate this pass.** .gitignore prevents new
   ones but does not remove existing .DS_Store/bytecode/cache entries.
8. **Synthetic data only.** The included corpus tests behavior and is not an
   empirical scientific benchmark.

None of these risks permits converting missing information into a truth value.

## Verification record

Focused checks completed during the UX pass:

~~~text
python3 scripts/bootstrap.py --venv <temporary>/venv
<temporary>/venv/bin/python examples/02_build_graph.py
Result: PASS

examples/01_quickstart.py through examples/07_run_research_experiment.py
Result: 7/7 PASS

SQLite create → context/evidence revisions → close → reopen
Result: PASS, 3 exact revisions restored

python3 scripts/bootstrap.py --venv <temporary>/venv --dev
Result: PASS; pytest 9.1.1, mypy 2.3.1, Ruff 0.16.3 installed
~~~

The final repository-wide command completed successfully:

~~~text
sh scripts/verify_core_ontology.sh
Status: PASS
Tests: 1,040 passed (993 module tests; 47 integration/benchmark/UX tests)
Static analysis: mypy PASS; Ruff lint PASS; Ruff format PASS
Benchmark smoke checks: validation, reputation, AI, API, security, economics,
and governance PASS
~~~

## Next usability work

The most valuable next bounded task is an ADR-backed umbrella packaging and
transactional ingestion contract. It should preserve module ownership, explicit
codec compatibility, authorization, provenance activities, rollback, and exact
revision histories while replacing the source-path bootstrap for released
users. It should not add automatic truth aggregation or widen specialist
module policy.
