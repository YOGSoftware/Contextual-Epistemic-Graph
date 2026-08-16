"""Path: a typed walk through the graph.

A :class:`Path` is an immutable, versioned, provenance-bearing walk: an ordered
sequence of NODE-kind Ids and the EDGE-kind Ids linking consecutive nodes. The
walk invariant (each edge connects its consecutive node pair) is guaranteed by
the traversal baseline that produces paths; the constructor enforces the
checks that are decidable from the stored Ids alone: edge count equals node
count minus one, every stored Id has the right kind, and nodes are not repeated
(simple paths). A path may be trivial (one node, no edges).
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .object import GraphObject

__all__ = ["Path"]

MAX_STEPS = 64


@dataclass(frozen=True, kw_only=True)
class Path(GraphObject):
    nodes: tuple[Id, ...]
    edges: tuple[Id, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PATH:
            raise MalformedInputError(
                f"Path.id must be a PATH-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.nodes, tuple) or not all(
            isinstance(n, Id) and n.kind is IdKind.NODE for n in self.nodes
        ):
            raise MalformedInputError("Path.nodes must be a tuple of NODE-kind Ids")
        if not isinstance(self.edges, tuple) or not all(
            isinstance(e, Id) and e.kind is IdKind.EDGE for e in self.edges
        ):
            raise MalformedInputError("Path.edges must be a tuple of EDGE-kind Ids")
        if len(self.nodes) == 0:
            raise MalformedInputError("Path requires at least one node")
        if len(self.edges) != len(self.nodes) - 1:
            raise MalformedInputError(
                "Path edges must number one less than nodes (a walk)"
            )
        if len(self.edges) > MAX_STEPS:
            raise ResourceLimitError(f"Path exceeds {MAX_STEPS} edges")
        if len(set(self.nodes)) != len(self.nodes):
            raise MalformedInputError("Path repeats a node; only simple paths")

    @property
    def length(self) -> int:
        """Number of edges in the path."""
        return len(self.edges)
