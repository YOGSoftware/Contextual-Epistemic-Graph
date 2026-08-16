"""Query: a typed traversal query value type.

A :class:`Query` names the graph node where a traversal starts and the maximum
number of edges to follow (``max_depth``). It is an immutable, versioned,
provenance-bearing request; the traversal that answers it is a separate,
auditable activity (see traversal.py). Depth is bounded to guard against
denial-of-service on exhaustive enumeration.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .object import GraphObject

__all__ = ["Query"]

MAX_DEPTH = 64


@dataclass(frozen=True, kw_only=True)
class Query(GraphObject):
    start: Id
    max_depth: int

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.QUERY:
            raise MalformedInputError(
                f"Query.id must be a QUERY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.start, Id):
            raise MalformedInputError(f"Query.start must be an Id, got {self.start!r}")
        if self.start.kind is not IdKind.NODE:
            raise MalformedInputError(
                f"Query.start must be a NODE-kind Id, got {self.start.kind}"
            )
        if isinstance(self.max_depth, bool) or not isinstance(self.max_depth, int):
            raise MalformedInputError(
                f"Query.max_depth must be an int, got {self.max_depth!r}"
            )
        if self.max_depth < 0:
            raise MalformedInputError("Query.max_depth must be non-negative")
        if self.max_depth > MAX_DEPTH:
            raise ResourceLimitError(f"Query.max_depth exceeds {MAX_DEPTH}")
