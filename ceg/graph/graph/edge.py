"""Edge: a typed, directed relation between two graph nodes.

An :class:`Edge` names a directed relation from ``source`` to ``target`` (both
NODE-kind Ids). Its type is an ontology :class:`~ontology.Term` — edge types are
ontology terms, never free strings (docs/KNOWLEDGE_GRAPH.md). ``derivation`` and
``derivation_version`` optionally name the exact derivation revision that
produced the edge; derived edges should name their derivation (a CEG constraint,
not enforced as a hard invariant). The relation term carries its own
identity/version/provenance; an edge never equates a relation with a truth
verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version
from ontology import Term

from .object import GraphObject

__all__ = ["Edge"]

MAX_TEXT_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class Edge(GraphObject):
    source: Id
    target: Id
    relation: Term
    derivation: Id | None = None
    derivation_version: Version | None = None
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.EDGE:
            raise MalformedInputError(
                f"Edge.id must be an EDGE-kind Id, got {self.id.kind}"
            )
        for name in ("source", "target"):
            value = getattr(self, name)
            if not isinstance(value, Id):
                raise MalformedInputError(f"Edge.{name} must be an Id, got {value!r}")
            if value.kind is not IdKind.NODE:
                raise MalformedInputError(
                    f"Edge.{name} must be a NODE-kind Id, got {value.kind}"
                )
        if self.source == self.target:
            raise MalformedInputError("Edge source and target must be distinct nodes")
        if not isinstance(self.relation, Term):
            raise MalformedInputError(
                f"Edge.relation must be an ontology Term, got {self.relation!r}"
            )
        if self.derivation is not None and (
            not isinstance(self.derivation, Id)
            or self.derivation.kind is not IdKind.DERIVATION
        ):
            raise MalformedInputError(
                "Edge.derivation must be a DERIVATION-kind Id or None"
            )
        if self.derivation is None and self.derivation_version is not None:
            raise MalformedInputError(
                "Edge.derivation_version must be None when derivation is None"
            )
        if self.derivation is not None and not isinstance(
            self.derivation_version, Version
        ):
            raise MalformedInputError(
                "Edge.derivation_version must be a Version when derivation is present"
            )
        if self.label is not None:
            if not isinstance(self.label, str) or self.label == "":
                raise MalformedInputError(
                    f"Edge.label must be a non-empty str or None, got {self.label!r}"
                )
            if len(self.label) > MAX_TEXT_LENGTH:
                raise ResourceLimitError(f"Edge.label exceeds {MAX_TEXT_LENGTH} chars")
