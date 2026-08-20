"""Shared envelope for retrieval domain objects and results.

Every retrieval record is an immutable, versioned, provenance-bearing value:
it carries a stable identity (:class:`Id`), a schema/method version
(:class:`Version`), a provenance reference (:class:`ProvenanceRef`), the time
it was produced, and an optional uncertainty note. This implements the
retrieval contract invariants: preserve identity, context, uncertainty, and
provenance; missing provenance is a typed failure.

Subclasses add their domain fields with ``kw_only=True`` (mirrors core's
:class:`EpistemicState`, ontology's :class:`OntologyObject`, graph's
:class:`GraphObject`, and context's :class:`ContextObject` pattern), so the
base fields may be passed positionally or by keyword.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["RetrievalObject"]


def _now() -> datetime:
    # Deterministic UTC timestamps for tests.
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class RetrievalObject:
    """Base value type for retrieval domain objects and derived results.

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
                f"RetrievalObject.id must be an Id, got {self.id!r}"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"RetrievalObject.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError(
                "RetrievalObject requires a provenance reference"
            )
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"RetrievalObject.provenance must be a ProvenanceRef, "
                f"got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"RetrievalObject.timestamp must be a datetime, got {self.timestamp!r}"
            )
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                f"RetrievalObject.uncertainty must be an Uncertainty or None, "
                f"got {self.uncertainty!r}"
            )
