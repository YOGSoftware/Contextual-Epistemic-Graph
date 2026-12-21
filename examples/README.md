# Executable CEG journeys

Run these files from the repository root after the source-checkout setup in
[`docs/QUICKSTART.md`](../docs/QUICKSTART.md). They use the implemented public
API and synthetic classroom data; no network,
LLM, or external service is required.

| File | Journey |
|---|---|
| `01_quickstart.py` | create, contextualize, inspect, and persist a claim |
| `02_build_graph.py` | create exact claim dependencies and inspect the graph |
| `03_query_and_retrieve.py` | run the lexical retrieval baseline and explain it |
| `04_validate_claim.py` | inspect recorded evidence and run conditional reasoning |
| `05_compare_contexts.py` | separate context mismatch from contradiction |
| `06_inspect_provenance.py` | trace an evidence activity to the session root |
| `07_run_research_experiment.py` | load a versioned corpus and record a reproducible result |
| `08_knowledgefi.py` | review a learner’s explanation, unlock a mock lesson and challenge a mistaken AI proposal |

The examples deliberately print limitations. Retrieval scores, evidence
directions, and procedural outcomes are never presented as truth.
