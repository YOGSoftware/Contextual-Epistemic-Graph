"""Traversal: deterministic enumeration of simple paths.

The graph contract exposes traversal over a :class:`Graph` under a distinct,
auditable :class:`TraversalActivity`. :func:`traverse` enumerates every simple
(directed, acyclic-in-path) walk starting at ``query.start`` with at most
``query.max_depth`` edges, and returns a :class:`TraversalResult` carrying the
found :class:`Path` records.

Semantics (a CEG baseline decision, not hard-coded example behavior):

- Traversal follows directed edges source -> target only; no edge is reversed.
- Dependency is *not* assumed acyclic: cycles are handled by restricting each
  enumerated path to simple walks (no repeated node), so a cyclic graph is
  traversed safely (docs/KNOWLEDGE_GRAPH.md: dependency is not assumed acyclic).
- A trivial path (the start node alone, zero edges) is a valid result.
- Ordering is deterministic: outgoing edges are explored by edge Id value.
- Abstention is never equated with a truth verdict: an empty path set is a
  legitimate result, and resource exhaustion is a typed failure, not silence.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .graph_ import Graph
from .object import GraphObject
from .path import Path
from .query import Query

__all__ = ["TraversalActivity", "TraversalResult", "traverse"]

MAX_METHOD_LENGTH = 256
MAX_PATHS = 10_000


@dataclass(frozen=True, kw_only=True)
class TraversalActivity(GraphObject):
    """The distinct activity that performs one traversal assessment."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"TraversalActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"TraversalActivity.method must be a non-empty str, got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"TraversalActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class TraversalResult(GraphObject):
    """The auditable outcome of traversing a graph from a query start.

    ``graph``/``graph_version`` name the traversed graph; ``start`` is the
    traversal origin; ``query``/``query_version`` name the query; ``paths`` are
    the enumerated simple paths; ``activity`` names the traversal activity and
    ``method`` the traversal method label.
    """

    graph: Id
    graph_version: Version
    start: Id
    query: Id
    query_version: Version
    paths: tuple[Path, ...]
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"TraversalResult.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.graph, Id) or self.graph.kind is not IdKind.GRAPH:
            raise MalformedInputError("TraversalResult.graph must be a GRAPH-kind Id")
        if not isinstance(self.graph_version, Version):
            raise MalformedInputError("TraversalResult.graph_version must be a Version")
        if not isinstance(self.start, Id) or self.start.kind is not IdKind.NODE:
            raise MalformedInputError("TraversalResult.start must be a NODE-kind Id")
        if not isinstance(self.query, Id) or self.query.kind is not IdKind.QUERY:
            raise MalformedInputError("TraversalResult.query must be a QUERY-kind Id")
        if not isinstance(self.query_version, Version):
            raise MalformedInputError("TraversalResult.query_version must be a Version")
        if not isinstance(self.paths, tuple) or not all(
            isinstance(p, Path) for p in self.paths
        ):
            raise MalformedInputError("TraversalResult.paths must be a tuple of Path")
        if len(self.paths) > MAX_PATHS:
            raise ResourceLimitError(f"TraversalResult exceeds {MAX_PATHS} paths")
        if len({path.id for path in self.paths}) != len(self.paths):
            raise MalformedInputError(
                "TraversalResult contains duplicate path identities"
            )
        for path in self.paths:
            if path.nodes[0] != self.start:
                raise MalformedInputError(
                    "TraversalResult path must begin at the result start node"
                )
            if path.version != self.version or path.provenance != self.provenance:
                raise MalformedInputError(
                    "TraversalResult path envelope must match result activity envelope"
                )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "TraversalResult.activity must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError("TraversalResult.method must be a non-empty str")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"TraversalResult.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _result_id(
    activity: TraversalActivity,
    graph: Graph,
    query: Query,
) -> Id:
    # Result identity binds the activity and the traversed graph/query, so two
    # distinct traversals under the same activity never collapse to one Id. A
    # stable digest bounds the derived id (core Id.value is capped), so
    # arbitrarily long ids cannot overflow the id limit (DoS guard).
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            f"{query.id.kind.value}:{query.id.value}@{query.version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"traversal-result:{hint}:{digest}")


def _path_id(
    activity: TraversalActivity,
    graph: Graph,
    query: Query,
    nodes: tuple[Id, ...],
    edges: tuple[Id, ...],
) -> Id:
    # Binds the path's node/edge sequence so distinct walks never share an Id.
    sequence = (
        "\x1f".join(f"{n.kind.value}:{n.value}" for n in nodes)
        + "|"
        + "\x1f".join(f"{e.kind.value}:{e.value}" for e in edges)
    )
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            f"{query.id.kind.value}:{query.id.value}@{query.version}\x1f"
            f"{sequence}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.PATH, f"path:{hint}:{digest}")


def traverse(
    graph: Graph,
    query: Query,
    activity: TraversalActivity,
) -> TraversalResult:
    """Enumerate every simple path from ``query.start`` up to ``query.max_depth``.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types, the activity shares an input's
    provenance reference, or the start node is absent from the graph; raises
    :class:`ResourceLimitError` when enumeration exceeds the path bound.
    """

    if not isinstance(graph, Graph):
        raise MalformedInputError(f"traverse graph must be a Graph, got {graph!r}")
    if not isinstance(query, Query):
        raise MalformedInputError(f"traverse query must be a Query, got {query!r}")
    if not isinstance(activity, TraversalActivity):
        raise MalformedInputError(
            f"traverse activity must be a TraversalActivity, got {activity!r}"
        )
    if activity.provenance in (graph.provenance, query.provenance):
        raise MalformedInputError(
            "traversal activity provenance must be distinct from input provenance"
        )

    start = query.start
    if graph.node_by_id(start) is None:
        raise MalformedInputError("traverse start node is not present in the graph")

    paths: list[Path] = []

    def visit(current: Id, nodes: tuple[Id, ...], edges: tuple[Id, ...]) -> None:
        if len(paths) >= MAX_PATHS:
            raise ResourceLimitError(f"traversal exceeds {MAX_PATHS} paths")
        paths.append(
            Path(
                id=_path_id(activity, graph, query, nodes, edges),
                nodes=nodes,
                edges=edges,
                version=activity.version,
                provenance=activity.provenance,
                timestamp=activity.timestamp,
            )
        )
        if len(edges) >= query.max_depth:
            return
        for edge in sorted(graph.edges_from(current), key=lambda e: (e.id.value,)):
            if edge.target in nodes:
                # simple paths only: never revisit a node in one walk
                continue
            visit(
                edge.target,
                nodes + (edge.target,),
                edges + (edge.id,),
            )

    visit(start, (start,), ())

    return TraversalResult(
        id=_result_id(activity, graph, query),
        graph=graph.id,
        graph_version=graph.version,
        start=start,
        query=query.id,
        query_version=query.version,
        paths=tuple(paths),
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
    )
