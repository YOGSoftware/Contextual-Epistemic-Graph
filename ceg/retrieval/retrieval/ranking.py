"""Ranking: the auditable, ordered result of a candidate recall.

A :class:`Ranking` is an immutable, versioned, provenance-bearing result
carrying the ordered :class:`Candidate` records produced by one retrieval
activity over a graph revision. It names the retrieval query (with its version),
the graph revision, and the derived :class:`IndexVersion` used. Candidates are
canonically ordered by score descending, then by recalled node Id value
ascending (a deterministic tiebreak), so a Ranking is by construction ordered.
An empty ``candidates`` tuple is legitimate abstention ("unknown is valid"),
never equated with a truth verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from .candidate import Candidate
from .index import IndexVersion
from .object import RetrievalObject

__all__ = ["Ranking"]

MAX_CANDIDATES = 1_000
MAX_METHOD_LENGTH = 256


@dataclass(frozen=True, kw_only=True)
class Ranking(RetrievalObject):
    query: Id
    query_version: Version
    graph: Id
    graph_version: Version
    graph_provenance: ProvenanceRef
    index: IndexVersion
    candidates: tuple[Candidate, ...]
    candidate_limit: int
    total_matches: int
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RANKING:
            raise MalformedInputError(
                f"Ranking.id must be a RANKING-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.query, Id) or self.query.kind is not IdKind.QUERY:
            raise MalformedInputError("Ranking.query must be a QUERY-kind Id")
        if not isinstance(self.query_version, Version):
            raise MalformedInputError("Ranking.query_version must be a Version")
        if not isinstance(self.graph, Id) or self.graph.kind is not IdKind.GRAPH:
            raise MalformedInputError("Ranking.graph must be a GRAPH-kind Id")
        if not isinstance(self.graph_version, Version):
            raise MalformedInputError("Ranking.graph_version must be a Version")
        if not isinstance(self.graph_provenance, ProvenanceRef):
            raise MalformedInputError(
                "Ranking.graph_provenance must be a ProvenanceRef"
            )
        if not isinstance(self.index, IndexVersion):
            raise MalformedInputError(
                f"Ranking.index must be an IndexVersion, got {self.index!r}"
            )
        if (
            self.index.graph != self.graph
            or self.index.graph_version != self.graph_version
        ):
            raise MalformedInputError(
                "Ranking.index must name the same graph revision as the Ranking"
            )
        if (
            self.index.version != self.version
            or self.index.provenance != self.provenance
        ):
            raise MalformedInputError(
                "Ranking.index envelope must match the ranking activity envelope"
            )
        if not isinstance(self.candidates, tuple) or not all(
            isinstance(c, Candidate) for c in self.candidates
        ):
            raise MalformedInputError(
                f"Ranking.candidates must be a tuple of Candidate, "
                f"got {self.candidates!r}"
            )
        if len(self.candidates) > MAX_CANDIDATES:
            raise ResourceLimitError(f"Ranking exceeds {MAX_CANDIDATES} candidates")
        if (
            isinstance(self.candidate_limit, bool)
            or not isinstance(self.candidate_limit, int)
            or not 1 <= self.candidate_limit <= MAX_CANDIDATES
        ):
            raise MalformedInputError(
                f"Ranking.candidate_limit must be within [1, {MAX_CANDIDATES}]"
            )
        if len(self.candidates) > self.candidate_limit:
            raise MalformedInputError(
                "Ranking candidates exceed the recorded candidate limit"
            )
        if (
            isinstance(self.total_matches, bool)
            or not isinstance(self.total_matches, int)
            or self.total_matches < len(self.candidates)
        ):
            raise MalformedInputError(
                "Ranking.total_matches must be an int at least as large as candidates"
            )
        if len({c.id for c in self.candidates}) != len(self.candidates):
            raise MalformedInputError("Ranking contains duplicate candidate identities")
        if len({c.node for c in self.candidates}) != len(self.candidates):
            raise MalformedInputError(
                "Ranking contains duplicate recalled node identities"
            )
        if any(
            candidate.version != self.version or candidate.provenance != self.provenance
            for candidate in self.candidates
        ):
            raise MalformedInputError(
                "Ranking candidate envelopes must match the ranking activity envelope"
            )
        for prev, cur in zip(self.candidates, self.candidates[1:]):
            # Canonical order: score descending; for equal scores, node Id value
            # ascending.
            if cur.score > prev.score or (
                cur.score == prev.score and cur.node.value < prev.node.value
            ):
                raise MalformedInputError(
                    "Ranking candidates are not in canonical descending order"
                )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError("Ranking.activity must be an ACTIVITY-kind Id")
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError("Ranking.method must be a non-empty str")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"Ranking.method exceeds {MAX_METHOD_LENGTH} chars"
            )

    @property
    def truncated(self) -> bool:
        """Whether candidate limiting omitted one or more lexical matches."""

        return self.total_matches > len(self.candidates)
