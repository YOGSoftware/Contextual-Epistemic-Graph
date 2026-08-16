"""Graph: the typed structural container for nodes and edges.

A :class:`Graph` is an immutable, versioned, provenance-bearing record holding
a set of :class:`Node` records and a set of :class:`Edge` records. Structural
integrity is enforced by construction: node/edge identities are unique, and
every edge endpoint must reference a node present in the graph. The graph is a
versioned projection of the underlying CEG objects; storage/adapters are owned
by the `storage` module, and derived indexes (e.g. induced subgraphs) are
reproducible and non-canonical.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .edge import Edge
from .node import Node
from .object import GraphObject

__all__ = ["Graph"]

MAX_NODES = 4_096
MAX_EDGES = 4_096
MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Graph(GraphObject):
    nodes: tuple[Node, ...] = ()
    edges: tuple[Edge, ...] = ()
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.GRAPH:
            raise MalformedInputError(
                f"Graph.id must be a GRAPH-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.nodes, tuple) or not all(
            isinstance(n, Node) for n in self.nodes
        ):
            raise MalformedInputError(
                f"Graph.nodes must be a tuple of Node, got {self.nodes!r}"
            )
        if len(self.nodes) > MAX_NODES:
            raise ResourceLimitError(f"Graph exceeds {MAX_NODES} nodes")
        if not isinstance(self.edges, tuple) or not all(
            isinstance(e, Edge) for e in self.edges
        ):
            raise MalformedInputError(
                f"Graph.edges must be a tuple of Edge, got {self.edges!r}"
            )
        if len(self.edges) > MAX_EDGES:
            raise ResourceLimitError(f"Graph exceeds {MAX_EDGES} edges")
        node_ids = tuple(n.id for n in self.nodes)
        if len(set(node_ids)) != len(node_ids):
            raise MalformedInputError("Graph contains duplicate node identities")
        edge_ids = tuple(e.id for e in self.edges)
        if len(set(edge_ids)) != len(edge_ids):
            raise MalformedInputError("Graph contains duplicate edge identities")
        present = set(node_ids)
        for edge in self.edges:
            if edge.source not in present:
                raise MalformedInputError(
                    "Graph edge references a source node not in the graph"
                )
            if edge.target not in present:
                raise MalformedInputError(
                    "Graph edge references a target node not in the graph"
                )
        if self.label is not None:
            if not isinstance(self.label, str) or self.label == "":
                raise MalformedInputError(
                    f"Graph.label must be a non-empty str or None, got {self.label!r}"
                )
            if len(self.label) > MAX_LABEL_LENGTH:
                raise ResourceLimitError(
                    f"Graph.label exceeds {MAX_LABEL_LENGTH} chars"
                )

    def node_by_id(self, node_id: Id) -> Node | None:
        """Return the node with ``node_id``, or None if absent."""
        self._validate_node_id(node_id)
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def edges_from(self, source: Id) -> tuple[Edge, ...]:
        """All edges whose source is ``source``, in insertion order."""
        self._validate_node_id(source)
        return tuple(e for e in self.edges if e.source == source)

    @staticmethod
    def _validate_node_id(value: Id) -> None:
        if not isinstance(value, Id) or value.kind is not IdKind.NODE:
            raise MalformedInputError("graph node lookup requires a NODE-kind Id")
