"""Shared envelope for ontology domain objects and results.

Every ontology result is an immutable, versioned, provenance-bearing value:
it carries a stable identity (:class:`Id`), a schema/method version
(:class:`Version`), a provenance reference (:class:`ProvenanceRef`), the time it
was produced, and an optional uncertainty note. This implements the ontology
contract invariants: preserve identity, context, uncertainty, and provenance;
missing provenance is a typed failure.

Subclasses add their domain fields with ``kw_only=True`` (mirrors core's
:class:`EpistemicState` pattern), so base fields may be passed positionally or
by keyword.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from core import Id, MalformedInputError, MissingProvenanceError, ProvenanceRef, Version

from .uncertainty import Uncertainty

__all__ = ["OntologyObject"]


def _now() -> datetime:
    # Deterministic UTC timestamps for tests.
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class OntologyObject:
    """Base value type for ontology domain objects and derived results.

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
                f"OntologyObject.id must be an Id, got {self.id!r}"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError(
                f"OntologyObject.version must be a Version, got {self.version!r}"
            )
        if self.provenance is None:
            raise MissingProvenanceError(
                "OntologyObject requires a provenance reference"
            )
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                f"OntologyObject.provenance must be a ProvenanceRef, "
                f"got {self.provenance!r}"
            )
        if not isinstance(self.timestamp, datetime):
            raise MalformedInputError(
                f"OntologyObject.timestamp must be a datetime, got {self.timestamp!r}"
            )
        if self.uncertainty is not None and not isinstance(
            self.uncertainty, Uncertainty
        ):
            raise MalformedInputError(
                f"OntologyObject.uncertainty must be an Uncertainty or None, "
                f"got {self.uncertainty!r}"
            )
