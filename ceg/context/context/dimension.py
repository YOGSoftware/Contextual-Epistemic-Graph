"""Dimension: a single structured applicability-condition axis.

A context is composed of applicability conditions such as time, place,
population, jurisdiction, frame, scale, procedure, and definitions
(docs/CONTEXTUAL_EPISTEMIC_GRAPH.md). A :class:`Dimension` is one such axis:
a ``key`` naming the axis and a ``value`` scoping it. An optional ``definition``
clarifies the term used on that axis; a missing definition means the dimension
is under-specified and comparison must abstain.

Values are external text, so they are validated and length-bounded (treated as
untrusted). A dimension value is a scoping statement, never a truth verdict.
"""

from __future__ import annotations

import builtins
from dataclasses import dataclass

from core import Id, MalformedInputError, ResourceLimitError
from ontology import Property

from .definition import Definition

__all__ = ["Dimension"]

MAX_VALUE_LENGTH = 1_024


@dataclass(frozen=True)
class Dimension:
    """A single applicability axis: ``key`` (axis name) and ``value`` (scoping).

    ``key`` is a non-empty, length-bounded axis name (e.g. "place", "time",
    "jurisdiction", "frame", "scale", "population", "procedure"). ``value`` is
    the scoping statement on that axis. ``definition`` optionally clarifies the
    term; if absent the dimension is under-specified.
    """

    property: Property
    value: str
    definition: Definition | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.property, Property):
            raise MalformedInputError(
                f"Dimension.property must be an ontology Property, "
                f"got {self.property!r}"
            )
        if not isinstance(self.value, str) or self.value == "":
            raise MalformedInputError(
                f"Dimension.value must be a non-empty str, got {self.value!r}"
            )
        if len(self.value) > MAX_VALUE_LENGTH:
            raise ResourceLimitError(
                f"Dimension.value exceeds {MAX_VALUE_LENGTH} chars"
            )
        if self.definition is not None and not isinstance(self.definition, Definition):
            raise MalformedInputError(
                f"Dimension.definition must be a Definition or None, "
                f"got {self.definition!r}"
            )

    @builtins.property
    def property_id(self) -> Id:
        """Canonical ontology property identity used for alignment."""
        return self.property.id
