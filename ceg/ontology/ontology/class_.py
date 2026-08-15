"""Class: an OWL-flavoured class vocabulary entry.

A :class:`Class` names a class of entities with an optional definition. It is a
vocabulary/definition record, not a graph structure: subclass/superclass
relations are edges owned by the `graph` module, not here. Missing definitions
are valid (abstention); a class is never a truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import IdKind, MalformedInputError, ResourceLimitError

from .object import OntologyObject

__all__ = ["Class", "ClassStatus"]

MAX_TEXT_LENGTH = 1_024


class ClassStatus(Enum):
    PROPOSED = "proposed"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


@dataclass(frozen=True, kw_only=True)
class Class(OntologyObject):
    label: str
    definition: str | None = None
    status: ClassStatus = ClassStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ONTOLOGY_CLASS:
            raise MalformedInputError("Class.id must be an ONTOLOGY_CLASS-kind Id")
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Class.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Class.label exceeds {MAX_TEXT_LENGTH} chars")
        if self.definition is not None and not isinstance(self.definition, str):
            raise MalformedInputError(
                f"Class.definition must be str or None, got {self.definition!r}"
            )
        if self.definition is not None and len(self.definition) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"Class.definition exceeds {MAX_TEXT_LENGTH} chars"
            )
        if not isinstance(self.status, ClassStatus):
            raise MalformedInputError(
                f"Class.status must be a ClassStatus, got {self.status!r}"
            )
