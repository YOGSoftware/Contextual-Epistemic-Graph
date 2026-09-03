"""Shared immutable envelope for auditable AI records."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from ._validation import validate_utc
from .uncertainty import Uncertainty

__all__ = ["AIObject"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, kw_only=True)
class AIObject:
    """Stable identity, schema version, lineage, UTC time, and uncertainty."""

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("AIObject.id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("AIObject.version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("AIObject requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError("AIObject.provenance must be a ProvenanceRef")
        validate_utc(self.timestamp, owner="AIObject.timestamp")
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                "AIObject.uncertainty must be Uncertainty or None"
            )
