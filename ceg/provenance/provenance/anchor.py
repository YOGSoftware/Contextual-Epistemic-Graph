"""Resolvable provenance anchors and explicit lineage roots."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

__all__ = ["ProvenanceAnchor"]

MAX_LABEL_LENGTH = 1_024


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class ProvenanceAnchor:
    """An append-only audit anchor addressed by ``ProvenanceRef``.

    ``parent=None`` is the explicit root/bootstrap rule. Non-root anchors must
    reference an already recorded parent when appended to a lineage store.
    """

    id: Id
    version: Version
    label: str
    parent: ProvenanceRef | None = None
    timestamp: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.PROVENANCE:
            raise MalformedInputError(
                "ProvenanceAnchor.id must be a PROVENANCE-kind Id"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError("ProvenanceAnchor.version must be a Version")
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError("ProvenanceAnchor.label must be a non-empty str")
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"ProvenanceAnchor.label exceeds {MAX_LABEL_LENGTH} chars"
            )
        if self.parent is not None and not isinstance(self.parent, ProvenanceRef):
            raise MalformedInputError(
                "ProvenanceAnchor.parent must be a ProvenanceRef or None"
            )
        if self.parent is not None and self.parent.record == self.id:
            raise MalformedInputError("ProvenanceAnchor cannot parent itself")
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError("ProvenanceAnchor.timestamp must be a datetime")
