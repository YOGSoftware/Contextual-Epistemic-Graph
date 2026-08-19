"""Shared immutable envelope for symbolic-reasoning values."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version


@dataclass(frozen=True, kw_only=True)
class SymbolicObject:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("symbolic object id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("symbolic object version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("symbolic object requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "symbolic object provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError(
                "symbolic object timestamp must be timezone-aware UTC"
            )
