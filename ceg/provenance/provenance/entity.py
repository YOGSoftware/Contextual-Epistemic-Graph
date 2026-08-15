"""ProvenanceEntity: the PROV-O entity record.

A :class:`ProvenanceEntity` is an identified, versioned, provenance-bearing
record of an entity whose lineage is being captured. It carries a stable
:class:`Id` of kind ENTITY, a schema version, a provenance reference, an
optional uncertainty note, and a human-readable ``label``. The label is
external text, so it is validated; it is never a truth verdict about the world.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import IdKind, MalformedInputError, ResourceLimitError

from .record import ProvenanceRecord

__all__ = ["ProvenanceEntity"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class ProvenanceEntity(ProvenanceRecord):
    label: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ENTITY:
            raise MalformedInputError(
                f"ProvenanceEntity.id must be an ENTITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"ProvenanceEntity.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"ProvenanceEntity.label exceeds {MAX_LABEL_LENGTH} chars"
            )
