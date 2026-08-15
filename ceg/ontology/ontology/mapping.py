"""Mapping: an alignment between two vocabulary entries.

A :class:`Mapping` relates a source term/class/property to a target, tagged with
a :class:`MappingKind` and a :class:`MappingStatus`. ``UNKNOWN`` kind is a valid
abstention: the relationship cannot be determined, so the module does not guess
a truth value ("unknown is valid"). ``QUARANTINED`` status marks a fabricated or
hostile mapping (security: fabricated artifacts are quarantined, not deleted).

A mapping is a vocabulary alignment record, not a graph edge: consumers
(graph/retrieval) instantiate it as needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import Id, IdKind, MalformedInputError

from .object import OntologyObject

__all__ = ["Mapping", "MappingKind", "MappingStatus"]


class MappingKind(Enum):
    """The kind of alignment between source and target.

    ``UNKNOWN`` is a valid abstention: the relationship is not determinable.
    """

    SAME_AS = "same_as"
    EQUIVALENT = "equivalent"
    NARROWER = "narrower"
    BROADER = "broader"
    RELATED = "related"
    UNKNOWN = "unknown"


class MappingStatus(Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    QUARANTINED = "quarantined"


@dataclass(frozen=True, kw_only=True)
class Mapping(OntologyObject):
    source: Id
    target: Id
    kind: MappingKind
    status: MappingStatus = MappingStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ONTOLOGY_MAPPING:
            raise MalformedInputError("Mapping.id must be an ONTOLOGY_MAPPING-kind Id")
        if not isinstance(self.source, Id):
            raise MalformedInputError(
                f"Mapping.source must be an Id, got {self.source!r}"
            )
        if not isinstance(self.target, Id):
            raise MalformedInputError(
                f"Mapping.target must be an Id, got {self.target!r}"
            )
        if self.source == self.target:
            raise MalformedInputError(
                "Mapping source and target must be distinct vocabulary entries"
            )
        if not isinstance(self.kind, MappingKind):
            raise MalformedInputError(
                f"Mapping.kind must be a MappingKind, got {self.kind!r}"
            )
        if not isinstance(self.status, MappingStatus):
            raise MalformedInputError(
                f"Mapping.status must be a MappingStatus, got {self.status!r}"
            )
