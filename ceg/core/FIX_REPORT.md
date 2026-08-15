# Core Identity Taxonomy Fix Report

## Resolution status

**RESOLVED on 2026-08-15 by ADR 0009.** Core now defines canonical ontology,
activity, derivation, and result ID kinds; completed modules enforce them and
cross-module tests cover the migration.

## Problem

`IdKind` is closed but lacks kinds for implemented activities, derivations,
ontology vocabulary records/properties/shapes, and derived comparison or
validation results. Modules therefore overload `ENTITY` or `CONTEXT` for
semantically different record categories.

## Root cause

Core's initial ID taxonomy preceded implementation of ontology, provenance, and
context contracts. Each downstream module selected an available kind locally,
so global category uniqueness is not enforced by the canonical ID type.

## Required fix

Record an ADR choosing either an extensible namespaced identity scheme or an
expanded stable `IdKind` taxonomy. Define migration/versioning rules and avoid
using record-class names as unversioned transport details. Preserve equality,
serialization, and backwards compatibility deliberately.

## Affected modules/interfaces

`core.IdKind`/`Id`; ontology object/activity/result IDs; provenance entity,
activity, agent, derivation, and provenance-record IDs; context activity/result
IDs; future graph, evidence, storage, API, and validation adapters.

## Tests required

- Cross-module IDs for distinct categories cannot compare equal.
- Serialization round trips preserve namespaces/kinds.
- Existing stored IDs have an explicit migration or compatibility path.
- Provenance activity IDs match ontology/context activity references.
- All completed-module unit/type/lint/integration gates pass.

## Definition of done

Every implemented public record category has an unambiguous canonical identity,
the decision and migration are documented, no module invents a parallel ID
type, and cross-module collision/round-trip tests pass.
