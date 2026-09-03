"""Shared immutable envelope for economics semantic records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["EconomicsObject"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, kw_only=True)
class EconomicsObject:
    """Stable identity, method/schema version, lineage, UTC time, and uncertainty."""

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("economics object id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("economics object version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("economics object requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "economics object provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError(
                "economics object timestamp must be timezone-aware UTC"
            )
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                "economics object uncertainty must be Uncertainty or None"
            )
