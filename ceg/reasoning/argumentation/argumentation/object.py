"""Shared immutable envelope for argumentation values."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version


@dataclass(frozen=True, kw_only=True)
class ArgumentationObject:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("argumentation object id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("argumentation object version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("argumentation object requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "argumentation object provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError(
                "argumentation object timestamp must be timezone-aware UTC"
            )
