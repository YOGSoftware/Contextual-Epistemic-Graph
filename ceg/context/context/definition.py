"""Definition: an explicit clarification of a term used in a context.

The CEG vocabulary invariant says missing definitions yield ``UNDERSPECIFIED``,
never a guessed truth value (see docs/CONTEXTUAL_EPISTEMIC_GRAPH.md). A
:class:`Definition` is the minimal clarification record a dimension may carry:
which ``term`` is being used, the ``text`` that defines or scopes it, and an
optional ``framework`` attribution (e.g. a legal jurisdiction, a reference
frame, or a religious/philosophical tradition). Framework attribution keeps the
definition contextual rather than a universal scalar.

A dimension without a definition is under-specified: its value cannot be
interpreted for comparison, so the comparator abstains rather than guessing.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import MalformedInputError, ResourceLimitError
from ontology import Term

__all__ = ["Definition"]

MAX_TEXT_LENGTH = 1_024


@dataclass(frozen=True)
class Definition:
    """An explicit clarification of a term used in a context dimension.

    ``term`` and ``text`` are required, non-empty, length-bounded strings.
    ``framework`` is an optional attribution of the definition's reference
    frame; if present it must be a non-empty string.
    """

    term: Term
    text: str
    framework: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.term, Term):
            raise MalformedInputError(
                f"Definition.term must be an ontology Term, got {self.term!r}"
            )
        if not isinstance(self.text, str) or self.text == "":
            raise MalformedInputError(
                f"Definition.text must be a non-empty str, got {self.text!r}"
            )
        if len(self.text) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Definition.text exceeds {MAX_TEXT_LENGTH} chars")
        if self.framework is not None:
            if not isinstance(self.framework, str) or self.framework == "":
                raise MalformedInputError(
                    f"Definition.framework must be a non-empty str or None, "
                    f"got {self.framework!r}"
                )
            if len(self.framework) > MAX_TEXT_LENGTH:
                raise ResourceLimitError(
                    f"Definition.framework exceeds {MAX_TEXT_LENGTH} chars"
                )
