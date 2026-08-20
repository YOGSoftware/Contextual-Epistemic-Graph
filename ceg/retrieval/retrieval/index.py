"""IndexVersion: the versioned, reproducible derived index a recall ran over.

A retrieval index is a *derived, non-canonical* projection of a graph revision
(docs/KNOWLEDGE_GRAPH.md: derived indexes are reproducible and non-canonical).
:class:`IndexVersion` records that projection: which graph revision it was built
from, how many distinct terms and nodes it covers, and a content-addressed
identity binding the term->node mapping. Reproducing the index from the same
graph revision yields the same IndexVersion.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from .object import RetrievalObject

__all__ = ["IndexVersion"]

MAX_TERMS = 1_024
MAX_NODES = 4_096


@dataclass(frozen=True, kw_only=True)
class IndexVersion(RetrievalObject):
    graph: Id
    graph_version: Version
    term_count: int
    node_count: int

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.INDEX_VERSION:
            raise MalformedInputError(
                f"IndexVersion.id must be an INDEX_VERSION-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.graph, Id) or self.graph.kind is not IdKind.GRAPH:
            raise MalformedInputError(
                f"IndexVersion.graph must be a GRAPH-kind Id, got {self.graph!r}"
            )
        if not isinstance(self.graph_version, Version):
            raise MalformedInputError(
                f"IndexVersion.graph_version must be a Version, "
                f"got {self.graph_version!r}"
            )
        for name, value in (
            ("term_count", self.term_count),
            ("node_count", self.node_count),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise MalformedInputError(
                    f"IndexVersion.{name} must be a non-negative int, got {value!r}"
                )
        if self.term_count > MAX_TERMS:
            raise ResourceLimitError(f"IndexVersion.term_count exceeds {MAX_TERMS}")
        if self.node_count > MAX_NODES:
            raise ResourceLimitError(f"IndexVersion.node_count exceeds {MAX_NODES}")
