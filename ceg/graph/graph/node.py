"""Node: a typed graph vertex.

A :class:`Node` is an immutable, versioned, provenance-bearing entry in a typed
graph. It carries a stable label and, optionally, a reference to an underlying
CEG domain object (``entity``: a CLAIM/EVIDENCE/CONTEXT/MODEL/...-kind Id). The
reference is optional: a node may be structural without naming a domain object
("unknown is valid"). When present, ``entity_version`` pins its exact immutable
revision. Node identity is its own NODE-kind Id, never equated with the
referenced entity's truth status.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from .object import GraphObject

__all__ = ["Node"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Node(GraphObject):
    label: str
    entity: Id | None = None
    entity_version: Version | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.NODE:
            raise MalformedInputError(
                f"Node.id must be a NODE-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Node.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Node.label exceeds {MAX_LABEL_LENGTH} chars")
        if self.entity is not None and not isinstance(self.entity, Id):
            raise MalformedInputError(
                f"Node.entity must be an Id or None, got {self.entity!r}"
            )
        if self.entity is None and self.entity_version is not None:
            raise MalformedInputError(
                "Node.entity_version must be None when entity is None"
            )
        if self.entity is not None and not isinstance(self.entity_version, Version):
            raise MalformedInputError(
                "Node.entity_version must be a Version when entity is present"
            )
