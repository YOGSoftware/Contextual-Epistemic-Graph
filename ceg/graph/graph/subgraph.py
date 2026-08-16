"""Subgraph: an induced, reproducible projection of a graph.

A :class:`Subgraph` names a subset of NODE-kind Ids and the EDGE-kind Ids whose
endpoints are both in that subset. It is an immutable, versioned,
provenance-bearing record. Subgraphs are derived, reproducible projections
(non-canonical indexes): the induction baseline guarantees every edge endpoint
is in ``nodes``, and the projection never mutates the source graph.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .object import GraphObject

__all__ = ["Subgraph"]

MAX_NODES = 4_096
MAX_EDGES = 4_096


@dataclass(frozen=True, kw_only=True)
class Subgraph(GraphObject):
    nodes: tuple[Id, ...]
    edges: tuple[Id, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.SUBGRAPH:
            raise MalformedInputError(
                f"Subgraph.id must be a SUBGRAPH-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.nodes, tuple) or not all(
            isinstance(n, Id) and n.kind is IdKind.NODE for n in self.nodes
        ):
            raise MalformedInputError("Subgraph.nodes must be a tuple of NODE-kind Ids")
        if not isinstance(self.edges, tuple) or not all(
            isinstance(e, Id) and e.kind is IdKind.EDGE for e in self.edges
        ):
            raise MalformedInputError("Subgraph.edges must be a tuple of EDGE-kind Ids")
        if len(self.nodes) > MAX_NODES:
            raise ResourceLimitError(f"Subgraph exceeds {MAX_NODES} nodes")
        if len(self.edges) > MAX_EDGES:
            raise ResourceLimitError(f"Subgraph exceeds {MAX_EDGES} edges")
        if len(set(self.nodes)) != len(self.nodes):
            raise MalformedInputError("Subgraph contains duplicate node identities")
        if len(set(self.edges)) != len(self.edges):
            raise MalformedInputError("Subgraph contains duplicate edge identities")
