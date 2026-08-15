"""Version-pinned references to lineage record revisions."""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, Version

__all__ = ["ActivityRevisionRef", "EntityRevisionRef"]


@dataclass(frozen=True)
class EntityRevisionRef:
    """An exact immutable revision of a provenance entity."""

    id: Id
    version: Version

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.ENTITY:
            raise MalformedInputError("EntityRevisionRef.id must be an ENTITY-kind Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("EntityRevisionRef.version must be a Version")


@dataclass(frozen=True)
class ActivityRevisionRef:
    """An exact immutable revision of a provenance activity."""

    id: Id
    version: Version

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                "ActivityRevisionRef.id must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.version, Version):
            raise MalformedInputError("ActivityRevisionRef.version must be a Version")
