"""Shared immutable audit envelope for security-owned records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from ._validation import validate_utc
from .uncertainty import Uncertainty

__all__ = ["SecurityObject"]


@dataclass(frozen=True, kw_only=True)
class SecurityObject:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("SecurityObject.id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("SecurityObject.version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("SecurityObject requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "SecurityObject.provenance must be a ProvenanceRef"
            )
        validate_utc(self.timestamp, owner="SecurityObject.timestamp")
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                "SecurityObject.uncertainty must be Uncertainty or None"
            )
