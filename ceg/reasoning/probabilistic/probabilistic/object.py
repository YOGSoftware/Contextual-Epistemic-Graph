"""Shared immutable envelope for probabilistic-reasoning values."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version


@dataclass(frozen=True, kw_only=True)
class ProbabilisticObject:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("probabilistic object id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("probabilistic object version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("probabilistic object requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "probabilistic object provenance must be a ProvenanceRef"
            )
        if not isinstance(
            self.timestamp, datetime
        ) or self.timestamp.utcoffset() != timedelta(0):
            raise MalformedInputError(
                "probabilistic object timestamp must be timezone-aware UTC"
            )
