"""Candidate: a claim proposition under novelty assessment.

A :class:`Candidate` is an immutable, versioned, provenance-bearing record of a
*proposed claim* whose novelty is being classified: the claim's stable identity
(:class:`Id`, CLAIM kind), the exact claim revision (:class:`Version`), the
claim's proposition text (external, untrusted), and its scoping
:class:`Context`.

This Candidate is the proposition under assessment and is distinct from the
`retrieval` module's recall Candidate (a graph node that matched a query):
retrieval proposes candidates; novelty classifies their novelty
(docs/AI_ARCHITECTURE.md). The candidate's stable identity is the claim itself,
so ``id`` is a CLAIM-kind Id and no separate identity kind is needed.

Invariants preserved here:
- identity, context, uncertainty, and provenance are preserved; missing
  provenance is a typed failure;
- the proposition and context are external and validated/bounded (treated as
  untrusted), never a truth verdict;
- the claim identity/version and the Candidate schema version stay distinct.
"""

from __future__ import annotations

from dataclasses import dataclass

from context import Context
from core import IdKind, MalformedInputError, Version

from ._validation import validate_untrusted_text
from .object import NoveltyObject

__all__ = ["Candidate"]

MAX_PROPOSITION_LENGTH = 4_096


@dataclass(frozen=True, kw_only=True)
class Candidate(NoveltyObject):
    claim_version: Version
    proposition: str
    context: Context

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.CLAIM:
            raise MalformedInputError(
                f"Candidate.id must be a CLAIM-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.claim_version, Version):
            raise MalformedInputError(
                f"Candidate.claim_version must be a Version, got {self.claim_version!r}"
            )
        validate_untrusted_text(
            self.proposition,
            owner="Candidate.proposition",
            limit=MAX_PROPOSITION_LENGTH,
        )
        if not isinstance(self.context, Context):
            raise MalformedInputError(
                f"Candidate.context must be a Context, got {self.context!r}"
            )
