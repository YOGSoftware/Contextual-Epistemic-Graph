"""Context: structured interpretation and applicability conditions.

A :class:`Context` is an immutable, versioned, provenance-bearing record of the
applicability conditions under which a claim, observation, or model is scoped:
time, place, population, jurisdiction, frame, scale, procedure, and definitions
(docs/CONTEXTUAL_EPISTEMIC_GRAPH.md). It carries a stable :class:`Id` of kind
CONTEXT, a schema version, a provenance reference, an optional uncertainty
note, a tuple of :class:`Dimension` applicability axes, and an optional
human-readable ``label``.

Invariants preserved here:
- identity, context, uncertainty, and provenance are preserved; missing
  provenance is a typed failure;
- dimension keys are unique (an applicability axis appears at most once);
- dimension count is bounded (resource-limit failure, denial-of-service guard);
- the ``label`` and dimension text are external and validated/bounded, never a
  truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import IdKind, MalformedInputError, ResourceLimitError

from .dimension import Dimension
from .object import ContextObject

__all__ = ["Context"]

MAX_LABEL_LENGTH = 1_024
MAX_DIMENSIONS = 1_024


@dataclass(frozen=True, kw_only=True)
class Context(ContextObject):
    dimensions: tuple[Dimension, ...]
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.CONTEXT:
            raise MalformedInputError(
                f"Context.id must be a CONTEXT-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.dimensions, tuple):
            raise MalformedInputError(
                f"Context.dimensions must be a tuple, got {self.dimensions!r}"
            )
        for d in self.dimensions:
            if not isinstance(d, Dimension):
                raise MalformedInputError(
                    f"Context.dimensions must contain Dimension values, got {d!r}"
                )
        if len(self.dimensions) > MAX_DIMENSIONS:
            raise ResourceLimitError(
                f"Context has more than {MAX_DIMENSIONS} dimensions"
            )
        keys = [d.property_id for d in self.dimensions]
        if len(set(keys)) != len(keys):
            raise MalformedInputError(
                "Context dimension keys must be unique (an axis appears once)"
            )
        if self.label is not None:
            if not isinstance(self.label, str) or self.label == "":
                raise MalformedInputError(
                    f"Context.label must be a non-empty str or None, got {self.label!r}"
                )
            if len(self.label) > MAX_LABEL_LENGTH:
                raise ResourceLimitError(
                    f"Context.label exceeds {MAX_LABEL_LENGTH} chars"
                )
