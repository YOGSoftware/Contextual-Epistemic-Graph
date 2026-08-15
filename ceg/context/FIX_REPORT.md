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
