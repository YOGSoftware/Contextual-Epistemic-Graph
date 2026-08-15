"""Source-dependence assessment: avoid double-counting dependent evidence.

Apparent corroboration is misleading when several reports copy one source
[DONG-ETAL-2009]: dependent evidence must not be treated as independent support.
:func:`assess_dependence` is a deterministic baseline over immutable inputs: it
classifies a set of evidence items as independent, dependent, or under-specified,
under a distinct :class:`EvidenceActivity` carrying method/version/provenance/time.

Dependence semantics (a CEG baseline decision, not hard-coded example behavior):

- ``INDEPENDENT``: no two items share a source and no item copies another
  assessed item; each item's support is treated as distinct.
- ``DEPENDENT``: some pair shares a source, or some item copies another assessed
  item; ``dependent`` names those items and ``sources`` the shared sources, so
  downstream avoids double-counting them.
- ``UNDERSPECIFIED``: abstention. Raised when there are no items to assess or a
  copy edge references an item outside the assessed set (an incomplete
  dependence graph); never a truth verdict ("unknown is valid").
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .assessment import EvidenceActivity
from .evidence_ import Evidence
from .object import EvidenceObject
from .uncertainty import Uncertainty

__all__ = [
    "DependenceAssessment",
    "DependenceRelation",
    "assess_dependence",
]

MAX_METHOD_LENGTH = 256
MAX_ITEMS = 1_024
MAX_DEPENDENT = 1_024
MAX_SOURCES = 1_024


class DependenceRelation(Enum):
    """Stable classification of the source-dependence of a set of evidence."""

    INDEPENDENT = "independent"
    DEPENDENT = "dependent"
    UNDERSPECIFIED = "underspecified"


@dataclass(frozen=True, kw_only=True)
class DependenceAssessment(EvidenceObject):
    """The auditable outcome of assessing the source dependence of a set.

    ``items`` are the EVIDENCE-kind ``Id`` values assessed; ``relation`` is the
    classification; ``dependent`` lists the evidence items that are dependent
    (share a source or copy another assessed item); ``sources`` lists the
    SOURCE-kind ``Id`` values shared by two or more items; ``activity`` names
    the assessment activity; ``method`` is the method label.
    """

    items: tuple[Id, ...]
    item_versions: tuple[Version, ...]
    relation: DependenceRelation
    dependent: tuple[Id, ...] = ()
    sources: tuple[Id, ...] = ()
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"DependenceAssessment.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.items, tuple) or not all(
            isinstance(k, Id) and k.kind is IdKind.EVIDENCE for k in self.items
        ):
            raise MalformedInputError(
                "DependenceAssessment.items must be a tuple of EVIDENCE-kind Id"
            )
        if len(self.items) > MAX_ITEMS:
            raise ResourceLimitError(f"DependenceAssessment exceeds {MAX_ITEMS} items")
        if not isinstance(self.item_versions, tuple) or not all(
            isinstance(version, Version) for version in self.item_versions
        ):
            raise MalformedInputError(
                "DependenceAssessment.item_versions must be a tuple of Version"
            )
        if len(self.item_versions) != len(self.items):
            raise MalformedInputError(
                "DependenceAssessment.item_versions must align with items"
            )
        if not isinstance(self.relation, DependenceRelation):
            raise MalformedInputError(
                f"DependenceAssessment.relation must be a DependenceRelation, "
                f"got {self.relation!r}"
            )
        if not isinstance(self.dependent, tuple) or not all(
            isinstance(k, Id) and k.kind is IdKind.EVIDENCE for k in self.dependent
        ):
            raise MalformedInputError(
                "DependenceAssessment.dependent must be a tuple of EVIDENCE-kind Id"
            )
        if len(self.dependent) > MAX_DEPENDENT:
            raise ResourceLimitError(
                f"DependenceAssessment exceeds {MAX_DEPENDENT} dependent items"
            )
        if not isinstance(self.sources, tuple) or not all(
            isinstance(k, Id) and k.kind is IdKind.SOURCE for k in self.sources
        ):
            raise MalformedInputError(
                "DependenceAssessment.sources must be a tuple of SOURCE-kind Id"
            )
        if len(self.sources) > MAX_SOURCES:
            raise ResourceLimitError(
                f"DependenceAssessment exceeds {MAX_SOURCES} sources"
            )
        if any(item not in self.items for item in self.dependent):
            raise MalformedInputError(
                "DependenceAssessment.dependent must be a subset of items"
            )
        if self.relation is DependenceRelation.DEPENDENT and not self.dependent:
            raise MalformedInputError(
                "DependenceAssessment DEPENDENT requires dependent items"
            )
        if self.relation is not DependenceRelation.DEPENDENT and (
            self.dependent or self.sources
        ):
            raise MalformedInputError(
                "DependenceAssessment dependent/source details require DEPENDENT"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "DependenceAssessment.activity must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                "DependenceAssessment.method must be a non-empty str"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"DependenceAssessment.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _dependence_id(activity: EvidenceActivity, items: tuple[Evidence, ...]) -> Id:
    # Result identity binds the activity and the assessed evidence ids/versions
    # (order-independent digest), so distinct assessments/revisions never
    # collapse. A stable digest bounds the derived id (DoS guard). The digest
    # deliberately omits source/copies/direction: identity follows the
    # versioned-record contract, and the classification is carried as data.
    parts = [f"{activity.id.kind.value}:{activity.id.value}@{activity.version}"]
    parts.extend(sorted(f"{e.id.kind.value}:{e.id.value}@{e.version}" for e in items))
    digest = hashlib.sha256("\x1f".join(parts).encode()).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"dependence-assessment:{hint}:{digest}")


def assess_dependence(
    items: tuple[Evidence, ...],
    activity: EvidenceActivity,
) -> DependenceAssessment:
    """Assess the source dependence of a set of evidence items.

    Deterministic over immutable inputs. Abstains (``UNDERSPECIFIED``) when the
    set is empty or a copy edge references an item outside the set (incomplete
    dependence graph). Raises :class:`MalformedInputError` for wrong argument
    types, shared activity provenance, or duplicate evidence ids.
    """

    if not isinstance(items, tuple) or not all(isinstance(e, Evidence) for e in items):
        raise MalformedInputError("assess_dependence items must be a tuple of Evidence")
    if not isinstance(activity, EvidenceActivity):
        raise MalformedInputError(
            f"assess_dependence activity must be an EvidenceActivity, got {activity!r}"
        )
    if len(items) > MAX_ITEMS:
        raise ResourceLimitError(f"assess_dependence exceeds {MAX_ITEMS} items")
    for evidence in items:
        if activity.provenance == evidence.provenance:
            raise MalformedInputError(
                "assessment activity provenance must be distinct from "
                "assessed evidence provenance"
            )

    ids = [e.id for e in items]
    if len(set(ids)) != len(ids):
        raise MalformedInputError(
            "assess_dependence items must have distinct evidence ids"
        )
    id_set = set(ids)

    def make(
        relation: DependenceRelation,
        dependent: tuple[Id, ...] = (),
        sources: tuple[Id, ...] = (),
        uncertainty: Uncertainty | None = None,
    ) -> DependenceAssessment:
        return DependenceAssessment(
            id=_dependence_id(activity, items),
            items=tuple(ids),
            item_versions=tuple(item.version for item in items),
            relation=relation,
            dependent=dependent,
            sources=sources,
            activity=activity.id,
            method=activity.method,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            uncertainty=uncertainty,
        )

    if len(items) == 0:
        return make(
            DependenceRelation.UNDERSPECIFIED,
            uncertainty=Uncertainty("no evidence items to assess"),
        )

    # A copy edge naming an item outside the assessed set means the dependence
    # graph is incomplete: abstain rather than guess.
    for evidence in items:
        if evidence.link.copies is not None and evidence.link.copies not in id_set:
            return make(
                DependenceRelation.UNDERSPECIFIED,
                uncertainty=Uncertainty(
                    "a copy edge references an item outside the assessed set"
                ),
            )

    # Shared sources: a source used by two or more items marks those items dependent.
    by_source: dict[Id, list[Id]] = {}
    for evidence in items:
        by_source.setdefault(evidence.link.source, []).append(evidence.id)

    dependent: set[Id] = set()
    shared_sources: set[Id] = set()
    for source, members in by_source.items():
        if len(members) >= 2:
            shared_sources.add(source)
            dependent.update(members)

    # Copy edges: an item that copies another assessed item is dependent on it.
    for evidence in items:
        if evidence.link.copies is not None:
            dependent.add(evidence.id)

    if not dependent:
        return make(DependenceRelation.INDEPENDENT)

    return make(
        DependenceRelation.DEPENDENT,
        dependent=tuple(dict.fromkeys(dep for dep in ids if dep in dependent)),
        sources=tuple(dict.fromkeys(s for s in by_source if s in shared_sources)),
    )
