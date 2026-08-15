"""Shared envelope for evidence domain objects and results.

Every evidence object is an immutable, versioned, provenance-bearing value: it
carries a stable identity (:class:`Id`), a schema/method version
(:class:`Version`), a provenance reference (:class:`ProvenanceRef`), the time it
was produced, and an optional uncertainty note. This implements the evidence
contract invariants: preserve identity, context, uncertainty, and provenance;
missing provenance is a typed failure.

Subclasses add their domain fields with ``kw_only=True`` (mirrors core's
:class:`EpistemicState`, ontology's :class:`OntologyObject`, provenance's
:class:`ProvenanceRecord`, and context's :class:`ContextObject` pattern), so all
fields — including the base fields — are keyword-only on the subclasses.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["EvidenceObject"]


def _now() -> datetime:
    # UTC timestamps. Result identity is digest-based and omits the timestamp,
    # so wall-clock time does not affect determinism of derived result ids.
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class EvidenceObject:
    """Base value type for evidence domain objects and derived results.

    All fields are required except ``timestamp`` (defaults to now) and
    ``uncertainty`` (optional). ``id`` is a stable core :class:`Id`;
    ``version`` is the schema/method version; ``provenance`` must reference a
    real provenance record.
    """

    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime = field(default_factory=_now)
    uncertainty: Uncertainty | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError(
                f"EvidenceObject.id must be an Id, got {self.id!r}"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"EvidenceObject.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError(
                "EvidenceObject requires a provenance reference"
            )
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"EvidenceObject.provenance must be a ProvenanceRef, "
                f"got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"EvidenceObject.timestamp must be a datetime, got {self.timestamp!r}"
            )
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                f"EvidenceObject.uncertainty must be an Uncertainty or None, "
                f"got {self.uncertainty!r}"
            )
