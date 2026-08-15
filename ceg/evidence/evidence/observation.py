"""Observation: the record that an artifact or occurrence was observed.

ADR 0003 separates a source artifact, the observation that it occurred, and the
interpretation of it (the evidence) because they have different provenance and
revision behavior. :class:`Observation` owns the middle term: an immutable,
versioned, provenance-bearing record that an observed ``artifact`` was seen or
occurred, with a human-readable ``label`` describing what was observed.

The ``artifact`` is an ``Id`` of kind ``SOURCE`` (a source artifact) or
``ENTITY`` (a recorded occurrence/entity); the label is external text and is
never a truth verdict about the world.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .object import EvidenceObject

__all__ = ["Observation"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Observation(EvidenceObject):
    artifact: Id
    label: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.OBSERVATION:
            raise MalformedInputError(
                f"Observation.id must be an OBSERVATION-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.artifact, Id):
            raise MalformedInputError(
                f"Observation.artifact must be an Id, got {self.artifact!r}"
            )
        if self.artifact.kind not in (IdKind.SOURCE, IdKind.ENTITY):
            raise MalformedInputError(
                f"Observation.artifact must be a SOURCE- or ENTITY-kind Id, "
                f"got {self.artifact.kind}"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Observation.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"Observation.label exceeds {MAX_LABEL_LENGTH} chars"
            )
