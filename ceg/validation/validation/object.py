"""Shared immutable envelope for validation records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["ValidationObject"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, kw_only=True)
class ValidationObject:
    """Identity, schema/method version, provenance, time, and uncertainty."""

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("validation object id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("validation object version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("validation object requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "validation object provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError(
                "validation object timestamp must be timezone-aware UTC"
            )
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                "validation object uncertainty must be Uncertainty or None"
            )
