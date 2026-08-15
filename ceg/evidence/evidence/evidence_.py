"""Evidence: an evidential artifact bearing on a claim.

An :class:`Evidence` item is the interpretation of an :class:`Observation` as
bearing on a ``claim`` (ADR 0003: represent observations/evidence independently
and link assessments to claims). It is an immutable, versioned,
provenance-bearing record that carries:

- ``observation`` / ``observation_version`` — the exact observation revision it
  interprets;
- ``claim`` — the CLAIM-kind ``Id`` it bears on;
- ``link`` — the :class:`SourceLink` recording the source it came from and any
  copy dependence (its ``item`` must equal this evidence's ``id``);
- ``direction`` — an optional, *declared* evidential bearing (SUPPORT / WEAKEN /
  NEUTRAL); ``None`` means no direction is stated ("unknown is valid").

The direction is declared by whoever records the evidence; the evidence module
never determines truth or infers a direction itself. The label is external text
and is never a truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from .object import EvidenceObject
from .source_link import SourceLink

__all__ = ["Evidence", "EvidenceDirection"]

MAX_LABEL_LENGTH = 1_024


class EvidenceDirection(Enum):
    """A declared evidential bearing of an evidence item on its claim.

    ``None`` (the optional field default) means no direction is stated;
    SUPPORT / WEAKEN / NEUTRAL are explicit declared bearings. This is an
    evidential direction, never a truth verdict about the claim.
    """

    SUPPORT = "support"
    WEAKEN = "weaken"
    NEUTRAL = "neutral"


@dataclass(frozen=True, kw_only=True)
class Evidence(EvidenceObject):
    observation: Id
    observation_version: Version
    claim: Id
    link: SourceLink
    direction: EvidenceDirection | None = None
    label: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.EVIDENCE:
            raise MalformedInputError(
                f"Evidence.id must be an EVIDENCE-kind Id, got {self.id.kind}"
            )
        if (
            not isinstance(self.observation, Id)
            or self.observation.kind is not IdKind.OBSERVATION
        ):
            raise MalformedInputError(
                f"Evidence.observation must be an OBSERVATION-kind Id, "
                f"got {self.observation!r}"
            )
        if not isinstance(self.observation_version, Version):
            raise MalformedInputError("Evidence.observation_version must be a Version")
        if not isinstance(self.claim, Id) or self.claim.kind is not IdKind.CLAIM:
            raise MalformedInputError(
                f"Evidence.claim must be a CLAIM-kind Id, got {self.claim!r}"
            )
        if not isinstance(self.link, SourceLink):
            raise MalformedInputError(
                f"Evidence.link must be a SourceLink, got {self.link!r}"
            )
        if self.link.item != self.id:
            raise MalformedInputError("Evidence.link.item must equal the evidence id")
        if self.direction is not None and not isinstance(
            self.direction, EvidenceDirection
        ):
            raise MalformedInputError(
                f"Evidence.direction must be an EvidenceDirection or None, "
                f"got {self.direction!r}"
            )
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Evidence.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Evidence.label exceeds {MAX_LABEL_LENGTH} chars")
