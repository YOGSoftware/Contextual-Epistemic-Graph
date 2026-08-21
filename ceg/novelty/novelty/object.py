"""Shared envelope for novelty domain objects and results.

Every novelty record is an immutable, versioned, provenance-bearing value: it
carries a stable identity (:class:`Id`), a schema/method version
(:class:`Version`), a provenance reference (:class:`ProvenanceRef`), the time
it was produced, and an optional uncertainty note. This implements the novelty
contract invariants: preserve identity, context, uncertainty, and provenance;
missing provenance is a typed failure.

Subclasses add their domain fields with ``kw_only=True`` (mirrors core's
:class:`EpistemicState`, ontology's :class:`OntologyObject`, graph's
:class:`GraphObject`, context's :class:`ContextObject`, and retrieval's
:class:`RetrievalObject` pattern), so the base fields may be passed positionally
or by keyword.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["NoveltyObject"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class NoveltyObject:
    """Base value type for novelty domain objects and derived results.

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
                f"NoveltyObject.id must be an Id, got {self.id!r}"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"NoveltyObject.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError(
                "NoveltyObject requires a provenance reference"
            )
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"NoveltyObject.provenance must be a ProvenanceRef, "
                f"got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"NoveltyObject.timestamp must be a datetime, got {self.timestamp!r}"
            )
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise MalformedInputError("NoveltyObject.timestamp must be timezone-aware")
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                f"NoveltyObject.uncertainty must be an Uncertainty or None, "
                f"got {self.uncertainty!r}"
            )
