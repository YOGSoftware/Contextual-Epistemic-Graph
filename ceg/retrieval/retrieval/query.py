"""Query: a typed candidate-retrieval query value type.

A retrieval :class:`Query` names the lexical :class:`terms` to recall against an
index and the maximum number of candidates to return (``max_candidates``). It is
an immutable, versioned, provenance-bearing request; the recall that answers it
is a separate, auditable activity (see retrieve.py). Terms are treated as
untrusted external text: each must be a non-empty, length-bounded string. The
count of terms and the candidate bound are both capped to guard against
denial-of-service on index recall.

This is the retrieval domain ``Query`` (candidate recall), distinct from the
graph module's traversal :class:`Query` (path enumeration); both carry a
``QUERY``-kind Id but answer different commands.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import IdKind, MalformedInputError, ResourceLimitError

from .object import RetrievalObject

__all__ = ["Query"]

MAX_TERMS = 64
MAX_TERM_LENGTH = 256
MAX_CANDIDATES = 1_000


@dataclass(frozen=True, kw_only=True)
class Query(RetrievalObject):
    terms: tuple[str, ...]
    max_candidates: int

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.QUERY:
            raise MalformedInputError(
                f"Query.id must be a QUERY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.terms, tuple) or len(self.terms) == 0:
            raise MalformedInputError(
                f"Query.terms must be a non-empty tuple, got {self.terms!r}"
            )
        if len(self.terms) > MAX_TERMS:
            raise ResourceLimitError(f"Query has more than {MAX_TERMS} terms")
        for term in self.terms:
            if not isinstance(term, str) or term == "":
                raise MalformedInputError(
                    f"Query term must be a non-empty str, got {term!r}"
                )
            if len(term) > MAX_TERM_LENGTH:
                raise ResourceLimitError(f"Query term exceeds {MAX_TERM_LENGTH} chars")
        if isinstance(self.max_candidates, bool) or not isinstance(
            self.max_candidates, int
        ):
            raise MalformedInputError(
                f"Query.max_candidates must be an int, got {self.max_candidates!r}"
            )
        if self.max_candidates <= 0:
            raise MalformedInputError("Query.max_candidates must be positive")
        if self.max_candidates > MAX_CANDIDATES:
            raise ResourceLimitError(f"Query.max_candidates exceeds {MAX_CANDIDATES}")
