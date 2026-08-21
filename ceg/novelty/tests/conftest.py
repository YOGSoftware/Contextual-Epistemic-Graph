"""Canonical builders for novelty tests."""

from __future__ import annotations

from datetime import datetime, timezone

from context import Context, Definition, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property, Term

from novelty import Candidate, NoveltyActivity

NOW = datetime(2026, 8, 20, tzinfo=timezone.utc)


def prov(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def property_record(value: str, *, label: str | None = None) -> Property:
    return Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, value),
        version=Version(1),
        provenance=prov(f"property:{value}"),
        label=label or value,
    )


def definition(value: str) -> Definition:
    return Definition(
        term=Term(
            id=Id(IdKind.ONTOLOGY_TERM, value),
            version=Version(1),
            provenance=prov(f"term:{value}"),
            label=value,
        ),
        text=f"defined {value}",
    )


def dimension(key: str, value: str, *, defined: bool = False) -> Dimension:
    return Dimension(
        property=property_record(key),
        value=value,
        definition=definition(key) if defined else None,
    )


def context_record(value: str, *dimensions: Dimension) -> Context:
    return Context(
        id=Id(IdKind.CONTEXT, value),
        version=Version(1),
        provenance=prov(f"context:{value}"),
        timestamp=NOW,
        dimensions=dimensions,
    )


def candidate(
    value: str,
    proposition: str = "A scoped proposition",
    context: Context | None = None,
    *,
    claim_version: Version | None = None,
    provenance: ProvenanceRef | None = None,
) -> Candidate:
    return Candidate(
        id=Id(IdKind.CLAIM, value),
        version=Version(1),
        claim_version=claim_version or Version(1),
        proposition=proposition,
        context=context or context_record(f"context:{value}", dimension("place", "A")),
        provenance=provenance or prov(f"candidate:{value}"),
        timestamp=NOW,
    )


def activity(
    value: str = "novelty:activity",
    *,
    version: Version | None = None,
    provenance: ProvenanceRef | None = None,
    context_provenance: ProvenanceRef | None = None,
) -> NoveltyActivity:
    return NoveltyActivity(
        id=Id(IdKind.ACTIVITY, value),
        version=version or Version(1),
        provenance=provenance or prov(f"activity:{value}"),
        timestamp=NOW,
        method="ceg.novelty.exact-context-v1",
        context_provenance=context_provenance or prov(f"context-activity:{value}"),
    )
