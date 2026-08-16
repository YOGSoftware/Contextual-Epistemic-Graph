"""CEG graph module.

Owns typed graph structure, traversal contracts, and transformations. Consumes
only core (stable identifiers, versions, provenance refs, typed failures) and
ontology (edge relation terms); its auditable, versioned results are consumed
by reasoning and retrieval. See ceg/graph/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Node, Edge, Path, Subgraph, Query (plus Graph, the structural
container).
Behavior: deterministic traversal (path enumeration) and transformation
(subgraph induction) baselines under distinct auditable activities.
Concrete persistence/storage adapters are owned by the `storage` module.
"""

from .edge import Edge
from .graph_ import Graph
from .node import Node
from .object import GraphObject
from .path import Path
from .query import Query
from .subgraph import Subgraph
from .transform import SubgraphResult, TransformActivity, induce_subgraph
from .traversal import TraversalActivity, TraversalResult, traverse
from .uncertainty import Uncertainty

__all__ = [
    "Edge",
    "Graph",
    "GraphObject",
    "Node",
    "Path",
    "Query",
    "Subgraph",
    "SubgraphResult",
    "TransformActivity",
    "TraversalActivity",
    "TraversalResult",
    "Uncertainty",
    "induce_subgraph",
    "traverse",
]
