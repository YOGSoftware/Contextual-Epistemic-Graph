"""Derivation: the PROV-O wasDerivedFrom lineage record.

A :class:`Derivation` is an identified, versioned, provenance-bearing record of
the lineage edge ``derived wasDerivedFrom used`` (optionally through an
``activity``). It carries a stable :class:`Id` of kind DERIVATION for the record
itself. Its entity and activity links pin exact immutable revisions so replaying
lineage never silently follows a newer record. An optional ``label`` records a
human-readable note; it is external text and is never a truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import IdKind, MalformedInputError, ResourceLimitError

from .record import ProvenanceRecord
from .revision import ActivityRevisionRef, EntityRevisionRef

__all__ = ["Derivation"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Derivation(ProvenanceRecord):
    derived: EntityRevisionRef
    used: EntityRevisionRef
    activity: ActivityRevisionRef | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.DERIVATION:
            raise MalformedInputError(
                f"Derivation.id must be a DERIVATION-kind Id, got {self.id.kind}"
            )
        for name in ("derived", "used"):
            value = getattr(self, name)
            if not isinstance(value, EntityRevisionRef):
                raise MalformedInputError(
                    f"Derivation.{name} must be an EntityRevisionRef, got {value!r}"
                )
        if self.activity is not None and not isinstance(
            self.activity, ActivityRevisionRef
        ):
            raise MalformedInputError(
                "Derivation.activity must be an ActivityRevisionRef or None, "
                f"got {self.activity!r}"
            )
        if self.derived == self.used:
            raise MalformedInputError(
                "Derivation must relate distinct entity revisions "
                "(derived and used must differ)"
            )
        if self.label is not None and (
            not isinstance(self.label, str) or self.label == ""
        ):
            raise MalformedInputError(
                f"Derivation.label must be a non-empty str or None, got {self.label!r}"
            )
        if self.label is not None and len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"Derivation.label exceeds {MAX_LABEL_LENGTH} chars"
            )
