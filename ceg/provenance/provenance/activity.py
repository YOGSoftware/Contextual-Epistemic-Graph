"""Activity: the PROV-O activity record.

An :class:`Activity` is an identified, versioned, provenance-bearing record of
an activity that generates or derives entities. It carries a stable
:class:`Id` of kind ACTIVITY, a schema version, a provenance reference, an
optional uncertainty note, and a human-readable ``label``. Its canonical
identity kind is ``ACTIVITY`` per ADR 0009.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import IdKind, MalformedInputError, ResourceLimitError

from .record import ProvenanceRecord

__all__ = ["Activity"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Activity(ProvenanceRecord):
    label: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"Activity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Activity.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Activity.label exceeds {MAX_LABEL_LENGTH} chars")
