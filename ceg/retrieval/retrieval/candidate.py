"""Candidate: a recalled retrieval candidate.

A :class:`Candidate` is an immutable, versioned, provenance-bearing record naming
a graph node that matched a retrieval query, together with the match :class:`score`
and the :class:`matched_terms` that produced it. It references the exact graph
revision (``node`` Id plus ``node_version``) so the recalled artifact is pinned.

The score is a *recall* match score (fraction of query terms matched), never a
truth verdict: retrieval proposes candidates; it does not determine truth
(docs/MODULE_MAP.md, AI_ARCHITECTURE.md). An empty candidate set in a ranking is
legitimate abstention ("unknown is valid"), not an error.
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

from .object import RetrievalObject

__all__ = ["Candidate"]

MAX_MATCHED_TERMS = 64
MAX_TERM_LENGTH = 256


@dataclass(frozen=True, kw_only=True)
class Candidate(RetrievalObject):
    node: Id
    node_version: Version
    node_provenance: ProvenanceRef
    score: float
    matched_terms: tuple[str, ...]
    entity: Id | None = None
    entity_version: Version | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.CANDIDATE:
            raise MalformedInputError(
                f"Candidate.id must be a CANDIDATE-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.node, Id) or self.node.kind is not IdKind.NODE:
            raise MalformedInputError(
                f"Candidate.node must be a NODE-kind Id, got {self.node!r}"
            )
        if not isinstance(self.node_version, Version):
            raise MalformedInputError(
                f"Candidate.node_version must be a Version, got {self.node_version!r}"
            )
        if not isinstance(self.node_provenance, ProvenanceRef):
            raise MalformedInputError(
                "Candidate.node_provenance must be a ProvenanceRef"
            )
        if (self.entity is None) != (self.entity_version is None):
            raise MalformedInputError(
                "Candidate.entity and entity_version must be supplied together"
            )
        if self.entity is not None and not isinstance(self.entity, Id):
            raise MalformedInputError("Candidate.entity must be an Id or None")
        if self.entity_version is not None and not isinstance(
            self.entity_version, Version
        ):
            raise MalformedInputError(
                "Candidate.entity_version must be a Version or None"
            )
        if isinstance(self.score, bool) or not isinstance(self.score, float):
            raise MalformedInputError(
                f"Candidate.score must be a float, got {self.score!r}"
            )
        if not 0.0 < self.score <= 1.0:
            raise MalformedInputError(
                f"Candidate.score must be within (0, 1], got {self.score}"
            )
        if not isinstance(self.matched_terms, tuple) or len(self.matched_terms) == 0:
            raise MalformedInputError(
                f"Candidate.matched_terms must be a non-empty tuple, "
                f"got {self.matched_terms!r}"
            )
        if len(self.matched_terms) > MAX_MATCHED_TERMS:
            raise ResourceLimitError(
                f"Candidate has more than {MAX_MATCHED_TERMS} matched terms"
            )
        if tuple(sorted(set(self.matched_terms))) != self.matched_terms:
            raise MalformedInputError(
                "Candidate.matched_terms must be unique and canonically sorted"
            )
        for term in self.matched_terms:
            if not isinstance(term, str) or term == "":
                raise MalformedInputError(
                    f"Candidate matched term must be a non-empty str, got {term!r}"
                )
            if len(term) > MAX_TERM_LENGTH:
                raise ResourceLimitError(
                    f"Candidate matched term exceeds {MAX_TERM_LENGTH} chars"
                )
            if not term.isascii() or not term.isalnum() or term != term.lower():
                raise MalformedInputError(
                    "Candidate matched terms must be normalized lowercase ASCII tokens"
                )
