"""Property: an OWL-flavoured property vocabulary entry.

A :class:`Property` names a property (datatype, object, or annotation) with an
optional definition and lifecycle status. It is a vocabulary record; the edges
that instantiate it are owned by the `graph` module.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import IdKind, MalformedInputError, ResourceLimitError

from .object import OntologyObject

__all__ = ["Property", "PropertyKind", "PropertyStatus"]

MAX_TEXT_LENGTH = 1_024


class PropertyKind(Enum):
    """The kind of property a term denotes (OWL-flavoured)."""

    DATATYPE = "datatype"
    OBJECT = "object"
    ANNOTATION = "annotation"


class PropertyStatus(Enum):
    PROPOSED = "proposed"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


@dataclass(frozen=True, kw_only=True)
class Property(OntologyObject):
    label: str
    definition: str | None = None
    property_kind: PropertyKind = PropertyKind.DATATYPE
    status: PropertyStatus = PropertyStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ONTOLOGY_PROPERTY:
            raise MalformedInputError(
                "Property.id must be an ONTOLOGY_PROPERTY-kind Id"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Property.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Property.label exceeds {MAX_TEXT_LENGTH} chars")
        if self.definition is not None and not isinstance(self.definition, str):
            raise MalformedInputError(
                f"Property.definition must be str or None, got {self.definition!r}"
            )
        if self.definition is not None and len(self.definition) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"Property.definition exceeds {MAX_TEXT_LENGTH} chars"
            )
        if not isinstance(self.property_kind, PropertyKind):
            raise MalformedInputError(
                f"Property.property_kind must be a PropertyKind, "
                f"got {self.property_kind!r}"
            )
        if not isinstance(self.status, PropertyStatus):
            raise MalformedInputError(
                f"Property.status must be a PropertyStatus, got {self.status!r}"
            )
