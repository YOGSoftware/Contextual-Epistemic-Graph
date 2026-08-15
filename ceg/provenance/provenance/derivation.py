"""Derivation: the PROV-O wasDerivedFrom lineage record.

A :class:`Derivation` is an identified, versioned, provenance-bearing record of
the lineage edge ``derived wasDerivedFrom used`` (optionally through an
``activity``). It carries a stable :class:`Id` of kind ENTITY for the record
itself, and ``derived``/``used`` references that must be ENTITY-kind :class:`Id`
values naming distinct entities. An optional ``label`` records a human-readable
note about the derivation; it is external text and is never a truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .record import ProvenanceRecord

__all__ = ["Derivation"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Derivation(ProvenanceRecord):
    derived: Id
    used: Id
    activity: Id | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.DERIVATION:
            raise MalformedInputError(
                f"Derivation.id must be a DERIVATION-kind Id, got {self.id.kind}"
            )
        for name in ("derived", "used"):
            value = getattr(self, name)
            if not isinstance(value, Id):
                raise MalformedInputError(
                    f"Derivation.{name} must be an Id, got {value!r}"
                )
            if value.kind is not IdKind.ENTITY:
                raise MalformedInputError(
                    f"Derivation.{name} must be an ENTITY-kind Id, got {value.kind}"
                )
        if self.activity is not None:
            if not isinstance(self.activity, Id):
                raise MalformedInputError(
                    f"Derivation.activity must be an Id, got {self.activity!r}"
                )
            if self.activity.kind is not IdKind.ACTIVITY:
                raise MalformedInputError(
                    f"Derivation.activity must be an ACTIVITY-kind Id, "
                    f"got {self.activity.kind}"
                )
        if self.derived == self.used:
            raise MalformedInputError(
                "Derivation must relate distinct entities "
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
