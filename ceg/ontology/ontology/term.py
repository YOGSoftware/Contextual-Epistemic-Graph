"""Term: the generic shared-vocabulary entry.

A :class:`Term` is a stable vocabulary entry: a label plus an optional
definition, tagged with a :class:`TermKind` (whether it denotes a class,
property, shape, mapping, or a plain term) and a :class:`TermStatus`. A term
without a definition is a valid placeholder (abstention is valid); the
definition is never a truth verdict about the world.

Identity, context, uncertainty, and provenance are preserved: the term carries
a stable :class:`Id`, a schema version, a provenance reference, and an optional
uncertainty note. Missing definitions yield an undefined term, never a guessed
meaning (``UNDERSPECIFIED`` is represented by ``definition=None``).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core import IdKind, MalformedInputError, ResourceLimitError

from .object import OntologyObject

__all__ = ["Term", "TermKind", "TermStatus"]

MAX_TEXT_LENGTH = 1_024


class TermKind(Enum):
    """What a vocabulary term denotes (OWL/RDF-flavoured)."""

    TERM = "term"
    CLASS = "class"
    PROPERTY = "property"
    SHAPE = "shape"
    MAPPING = "mapping"


class TermStatus(Enum):
    """Lifecycle status of a vocabulary term.

    ``QUARANTINED`` marks a term whose provenance/definition is fabricated or
    hostile (security: fabricated artifacts are quarantined, not deleted).
    """

    PROPOSED = "proposed"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    QUARANTINED = "quarantined"


@dataclass(frozen=True, kw_only=True)
class Term(OntologyObject):
    label: str
    definition: str | None = None
    term_kind: TermKind = TermKind.TERM
    status: TermStatus = TermStatus.PROPOSED

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ONTOLOGY_TERM:
            raise MalformedInputError("Term.id must be an ONTOLOGY_TERM-kind Id")
        if not isinstance(self.label, str) or self.label == "":
            raise MalformedInputError(
                f"Term.label must be a non-empty str, got {self.label!r}"
            )
        if len(self.label) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Term.label exceeds {MAX_TEXT_LENGTH} chars")
        if self.definition is not None and not isinstance(self.definition, str):
            raise MalformedInputError(
                f"Term.definition must be str or None, got {self.definition!r}"
            )
        if self.definition is not None and len(self.definition) > MAX_TEXT_LENGTH:
            raise ResourceLimitError(f"Term.definition exceeds {MAX_TEXT_LENGTH} chars")
        if not isinstance(self.term_kind, TermKind):
            raise MalformedInputError(
                f"Term.term_kind must be a TermKind, got {self.term_kind!r}"
            )
        if not isinstance(self.status, TermStatus):
            raise MalformedInputError(
                f"Term.status must be a TermStatus, got {self.status!r}"
            )

    @property
    def defined(self) -> bool:
        """Whether the term has a non-empty definition."""
        return self.definition is not None and self.definition != ""
