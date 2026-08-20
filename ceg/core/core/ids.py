"""Stable identifiers for the CEG core module.

:class:`Id` is an immutable, hashable stable identity ``(kind, value)``. The
raw ``value`` is the stable part; versioned revisions of an entity are handled
by wrapping an :class:`Id` in a versioned result (see version.py). Ids are
created from untrusted external text, so construction validates input
(security requirement: treat external text as untrusted).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from enum import Enum

from .errors import MalformedInputError, ResourceLimitError

# Resource bound on identifier length (denial-of-service guard).
MAX_ID_LENGTH = 1024

__all__ = ["Id", "IdKind"]


class IdKind(Enum):
    """The kind of entity an Id identifies.

    Covers the domain objects named across the CEG module map. Epistemic code
    never equates any of these kinds with truth; an Id is an identity, not a
    verdict.
    """

    CLAIM = "claim"
    EVIDENCE = "evidence"
    CONTEXT = "context"
    MODEL = "model"
    ASSUMPTION = "assumption"
    ARGUMENT = "argument"
    OBSERVATION = "observation"
    SOURCE = "source"
    AGENT = "agent"
    ENTITY = "entity"
    PROVENANCE = "provenance"
    REVIEW = "review"
    PROPOSAL = "proposal"
    DECISION = "decision"
    ONTOLOGY_TERM = "ontology_term"
    ONTOLOGY_CLASS = "ontology_class"
    ONTOLOGY_PROPERTY = "ontology_property"
    ONTOLOGY_SHAPE = "ontology_shape"
    ONTOLOGY_MAPPING = "ontology_mapping"
    ACTIVITY = "activity"
    DERIVATION = "derivation"
    RESULT = "result"
    # graph module domain objects (ceg/graph/AGENTS.md): typed graph structure,
    # traversal contracts, and transformations.
    NODE = "node"
    EDGE = "edge"
    PATH = "path"
    SUBGRAPH = "subgraph"
    QUERY = "query"
    GRAPH = "graph"
    # storage module domain objects (ceg/storage/AGENTS.md): append-only audit
    # events and reproducible snapshots owned by the technology-neutral port.
    EVENT = "event"
    SNAPSHOT = "snapshot"
    # retrieval module domain objects (ceg/retrieval/AGENTS.md): lexical,
    # semantic, graph, citation, and hybrid candidate retrieval.
    CANDIDATE = "candidate"
    RANKING = "ranking"
    INDEX_VERSION = "index_version"


@dataclass(frozen=True)
class Id:
    """A stable, immutable identifier for a CEG entity.

    Identity is preserved by construction: two Ids with the same kind and value
    are equal and hash identically. Validation rejects malformed and hostile
    input (empty, control characters, overlong values).
    """

    kind: IdKind
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.kind, IdKind):
            raise MalformedInputError(f"Id kind must be an IdKind, got {self.kind!r}")
        if not isinstance(self.value, str):
            raise MalformedInputError(f"Id value must be a str, got {self.value!r}")
        if self.value == "":
            raise MalformedInputError("Id value must be non-empty")
        if len(self.value) > MAX_ID_LENGTH:
            raise ResourceLimitError(
                f"Id value exceeds {MAX_ID_LENGTH} chars (got {len(self.value)})"
            )
        # Reject control/format characters and unicode line/paragraph separators
        # (C0, C1, DEL, plus Zl/Zp) in external input.
        if any(self._is_control(ch) for ch in self.value):
            raise MalformedInputError("Id value must not contain control characters")

    @staticmethod
    def _is_control(ch: str) -> bool:
        cat = unicodedata.category(ch)
        return cat[0] == "C" or cat == "Zl" or cat == "Zp"

    def __str__(self) -> str:
        return f"{self.kind.value}:{self.value}"
