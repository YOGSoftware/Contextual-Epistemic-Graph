# Context–Ontology Vocabulary Integration Fix Report

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0009.** Context now depends on ontology;
dimensions carry versioned/provenance-bearing `Property` records, definitions
carry ontology `Term` records, comparison aligns canonical property IDs and
versions, and ambiguous equal labels or version differences abstain.

## Problem

Context declares ontology as a direct upstream dependency, but the package does
not consume or depend on `ceg-ontology`. `Dimension.key`, `Dimension.value`, and
the local `Definition` use independent strings/value types, so canonical
ontology identity, mappings, vocabulary versions, and provenance are lost at
the context boundary.

## Root cause

The context equality baseline was implemented before a context-specific
ontology binding was designed. Local strings made the prototype self-contained
but bypass the module map's shared-vocabulary ownership.

## Required fix

Create an ADR and a small typed binding from context dimensions/definitions to
canonical ontology IDs and versions. Decide which display/value text remains
context-owned and how ontology mappings affect comparison. Do not move context
comparison policy into ontology or duplicate ontology records inside context.

## Affected modules/interfaces

`context.Dimension`, `Definition`, `Context`, `compare_contexts`, context
package dependencies; ontology `Term`/`Property`/`Mapping`; future reasoning,
novelty, validation, storage, and API adapters.

## Tests required

- Equal display strings with different ontology IDs do not silently align.
- Canonically mapped terms align only under an explicit mapping/version rule.
- Vocabulary ID/version/provenance survive comparison results or their audit
  inputs.
- Missing/ambiguous/deprecated/quarantined vocabulary yields typed failure or
  explicit abstention.
- Existing context examples and all four-module gates pass.

## Definition of done

Context consumes the documented ontology contract without a circular import;
dimension vocabulary identity/version/provenance are auditable; comparison
semantics and migration are ADR-documented; contract/adversarial tests pass.

---

# Open Follow-up: Context Benchmark and Golden Fixtures

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0017.** The checksum-pinned CC0 fixture corpus,
false-conflict sentinel, reproducible benchmark, preservation tests, and report
are implemented. The measured naïve downstream false-conflict risk remains a
documented limitation, not an unresolved fixture-contract defect.

## Problem

The exact comparison baseline passes its contract tests but has no published,
versioned fixture corpus or false-conflict benchmark, so the module guide's
benchmark milestone remains incomplete.

## Root cause

ADR 0008 deliberately stabilized conservative equality/abstention semantics
before enough representative context pairs existed to justify tolerance rules.

## Required fix

Publish licensed/versioned context-pair fixtures, expected relations and
annotation provenance; measure accuracy, abstention and false-conflict rates
with confidence intervals and reproducible seeds. Change comparison policy only
through a benchmark-supported ADR.

## Affected modules/interfaces

`context.compare_contexts` and its fixture/benchmark boundary; downstream
`models` applicability and symbolic/probabilistic/argumentation inputs.

## Tests required

Fixture loading/version checks, deterministic replay, vocabulary-ID/version
adversarial cases, context refinements/mismatches/underspecification, subgroup
error analysis, and the full nine-module gate.

## Definition of done

The benchmark artifact meets `ceg/context/AGENTS.md`, results and limitations
are published, existing context/provenance contracts remain lossless, and any
semantic change is ADR-documented with all integration gates green.
