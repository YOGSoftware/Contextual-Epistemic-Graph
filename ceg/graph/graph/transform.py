"""Transformation: deterministic induction of a subgraph.

The graph contract exposes transformations over a :class:`Graph` under a
distinct, auditable :class:`TransformActivity`. :func:`induce_subgraph` projects
the graph onto a selected set of NODE-kind Ids, keeping exactly the edges whose
endpoints are both in the selection, and returns a :class:`SubgraphResult`
carrying the induced :class:`Subgraph`.

Semantics (a CEG baseline decision, not hard-coded example behavior):

- The induced subgraph is a *derived, reproducible projection*: it never
  mutates the source graph and is deterministic over immutable inputs
  (docs/KNOWLEDGE_GRAPH.md: derived indexes are reproducible and non-canonical).
- Every selected node must already be present in the graph; a selection naming
  an absent node is a typed input failure, not silent filtering.
- The projection preserves the selected edge identities; it does not infer
  relations (no causal inference from correlation [PEARL-2009]).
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
from .subgraph import Subgraph

__all__ = ["SubgraphResult", "TransformActivity", "induce_subgraph"]

MAX_METHOD_LENGTH = 256
MAX_SELECTED = 4_096


@dataclass(frozen=True, kw_only=True)
class TransformActivity(GraphObject):
    """The distinct activity that performs one graph transformation."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"TransformActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"TransformActivity.method must be a non-empty str, got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"TransformActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class SubgraphResult(GraphObject):
    """The auditable outcome of inducing a subgraph from a graph.

    ``graph``/``graph_version`` name the source graph; ``subgraph`` is the
    induced projection; ``activity`` names the transformation activity and
    ``method`` the transformation method label.
    """

    graph: Id
    graph_version: Version
    subgraph: Subgraph
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"SubgraphResult.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.graph, Id) or self.graph.kind is not IdKind.GRAPH:
            raise MalformedInputError("SubgraphResult.graph must be a GRAPH-kind Id")
        if not isinstance(self.graph_version, Version):
            raise MalformedInputError("SubgraphResult.graph_version must be a Version")
        if not isinstance(self.subgraph, Subgraph):
            raise MalformedInputError("SubgraphResult.subgraph must be a Subgraph")
        if self.subgraph.version != self.version:
            raise MalformedInputError(
                "SubgraphResult.subgraph version must match result version"
            )
        if self.subgraph.provenance != self.provenance:
            raise MalformedInputError(
                "SubgraphResult.subgraph provenance must match result provenance"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "SubgraphResult.activity must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError("SubgraphResult.method must be a non-empty str")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"SubgraphResult.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _project_id(
    activity: TransformActivity,
    graph: Graph,
    node_ids: tuple[Id, ...],
) -> Id:
    # Projection identity binds the activity, the source graph, and the
    # *sorted* selected node set, so the derived subgraph id is reproducible
    # regardless of selection order and never collapses distinct projections.
    selection = "\x1f".join(sorted(f"{n.kind.value}:{n.value}" for n in node_ids))
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            f"{selection}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.SUBGRAPH, f"subgraph:{hint}:{digest}")


def _result_id(
    activity: TransformActivity,
    graph: Graph,
    node_ids: tuple[Id, ...],
) -> Id:
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{graph.id.kind.value}:{graph.id.value}@{graph.version}\x1f"
            + "\x1f".join(sorted(f"{n.kind.value}:{n.value}" for n in node_ids))
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"subgraph-result:{hint}:{digest}")


def induce_subgraph(
    graph: Graph,
    node_ids: tuple[Id, ...],
    activity: TransformActivity,
) -> SubgraphResult:
    """Induce the subgraph of ``graph`` over ``node_ids``.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types, the activity shares an input's
    provenance reference, selection names a node absent from the graph, or the
    selection repeats a node identity; raises :class:`ResourceLimitError` when
    the selection exceeds the bound.
    """

    if not isinstance(graph, Graph):
        raise MalformedInputError(
            f"induce_subgraph graph must be a Graph, got {graph!r}"
        )
    if not isinstance(node_ids, tuple) or not all(
        isinstance(n, Id) and n.kind is IdKind.NODE for n in node_ids
    ):
        raise MalformedInputError(
            "induce_subgraph node_ids must be a tuple of NODE-kind Ids"
        )
    if not isinstance(activity, TransformActivity):
        raise MalformedInputError(
            f"induce_subgraph activity must be a TransformActivity, got {activity!r}"
        )
    if activity.provenance == graph.provenance:
        raise MalformedInputError(
            "transformation activity provenance must be distinct from graph provenance"
        )
    if len(node_ids) > MAX_SELECTED:
        raise ResourceLimitError(
            f"induce_subgraph selection exceeds {MAX_SELECTED} nodes"
        )
    if len(set(node_ids)) != len(node_ids):
        raise MalformedInputError("induce_subgraph selection repeats a node identity")

    present = {n.id for n in graph.nodes}
    for node_id in node_ids:
        if node_id not in present:
            raise MalformedInputError(
                "induce_subgraph selects a node absent from the graph"
            )

    canonical_node_ids = tuple(sorted(node_ids, key=lambda node_id: node_id.value))
    selected: set[Id] = set(canonical_node_ids)
    kept_edges = tuple(
        e.id for e in graph.edges if e.source in selected and e.target in selected
    )

    subgraph = Subgraph(
        id=_project_id(activity, graph, canonical_node_ids),
        nodes=canonical_node_ids,
        edges=kept_edges,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
    )

    return SubgraphResult(
        id=_result_id(activity, graph, canonical_node_ids),
        graph=graph.id,
        graph_version=graph.version,
        subgraph=subgraph,
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
    )
