"""Assumption: a premise accepted within a model.

An assumption is an explicit premise that a model or theory accepts within its
reasoning (docs/CONTEXTUAL_EPISTEMIC_GRAPH.md: "Assumption: premise accepted
within an inference or model"). It is a scoping statement, never a truth
verdict: accepting a premise is distinct from claiming it is true.

Assumptions are components of a :class:`Model` record (mirrors how context's
:class:`Dimension` is a component of :class:`Context`); they are not separate
Id-bearing records in this baseline. Each carries an explicit ``text`` premise
and an optional ontology :class:`Term` that names the vocabulary used.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import MalformedInputError, ResourceLimitError
from ontology import Term

__all__ = ["Assumption"]

MAX_TEXT_LENGTH = 1_024


@dataclass(frozen=True)
class Assumption:
    """An explicit premise accepted within a model.

    ``text`` is a non-empty, length-bounded statement of the premise.
    ``term`` is an optional ontology :class:`Term` that names the vocabulary
    used by the premise.
    """

    text: str
    term: Term | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.text, str) or self.text == "":
            raise MalformedInputError(
                f"Assumption.text must be a non-empty str, got {self.text!r}"
            )
        if len(self.text) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(
                f"Assumption.text exceeds {MAX_TEXT_LENGTH} chars"
            )
        if self.term is not None and not isinstance(self.term, Term):
            raise MalformedInputError(
                f"Assumption.term must be an ontology Term or None, "
                f"got {self.term!r}"
            )
