"""CEG retrieval module.

Owns lexical, semantic, graph, citation, and hybrid candidate retrieval.
Consumes only core (stable identifiers, versions, provenance refs, typed
failures), ontology (vocabulary), and graph (typed graph structure); its
auditable, versioned results are consumed by novelty and AI. See
ceg/retrieval/AGENTS.md and docs/MODULE_MAP.md.

Domain objects: Query, Candidate, Ranking, IndexVersion.
Behavior: a deterministic lexical candidate-recall baseline (retrieve) under a
distinct RetrievalActivity; semantic/graph/citation/hybrid adapters and
aggregation/ranking tradeoffs remain open until benchmarked.
Concrete persistence/storage adapters are owned by the `storage` module.
"""

from .candidate import Candidate
from .index import IndexVersion
from .object import RetrievalObject
from .query import Query
from .ranking import Ranking
from .retrieve import RetrievalActivity, retrieve
from .uncertainty import Uncertainty

__all__ = [
    "Candidate",
    "IndexVersion",
    "Query",
    "Ranking",
    "RetrievalActivity",
    "RetrievalObject",
    "Uncertainty",
    "retrieve",
]
