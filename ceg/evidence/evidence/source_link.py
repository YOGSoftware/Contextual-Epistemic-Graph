"""SourceLink: one source-dependence edge for an evidence item.

Source dependence is the evidence module's research contribution: apparent
corroboration is misleading when several reports copy one source
[DONG-ETAL-2009]. A :class:`SourceLink` records, for one evidence item, the
``source`` it came from and, optionally, the ``copies`` field naming another
evidence item that this item copies/derives from.

A link is a semantic edge, not an identity-bearing record: it inherits the
provenance/version of the :class:`Evidence` that embeds it (the same pattern as
context's nested ``Dimension``). ``item`` must be an EVIDENCE-kind ``Id``,
``source`` a SOURCE-kind ``Id``, and ``copies`` (when present) an EVIDENCE-kind
``Id`` distinct from ``item`` with a required ``copies_version`` identifying
the exact copied revision.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, Version

__all__ = ["SourceLink"]


@dataclass(frozen=True)
class SourceLink:
    item: Id
    source: Id
    copies: Id | None = None
    copies_version: Version | None = None

    def __post_init__(self) -> None:
        for name, expected in (
            ("item", IdKind.EVIDENCE),
            ("source", IdKind.SOURCE),
        ):
            value = getattr(self, name)
            if not isinstance(value, Id):
                raise MalformedInputError(
                    f"SourceLink.{name} must be an Id, got {value!r}"
                )
            if value.kind is not expected:
                raise MalformedInputError(
                    f"SourceLink.{name} must be a {expected.name}-kind Id, "
                    f"got {value.kind}"
                )
        if self.copies is not None:
            if not isinstance(self.copies, Id):
                raise MalformedInputError(
                    f"SourceLink.copies must be an Id or None, got {self.copies!r}"
                )
            if self.copies.kind is not IdKind.EVIDENCE:
                raise MalformedInputError(
                    f"SourceLink.copies must be an EVIDENCE-kind Id, "
                    f"got {self.copies.kind}"
                )
            if self.copies == self.item:
                raise MalformedInputError(
                    "SourceLink.copies must name a distinct evidence item"
                )
            if not isinstance(self.copies_version, Version):
                raise MalformedInputError(
                    "SourceLink.copies_version must be a Version when copies is set"
                )
        elif self.copies_version is not None:
            raise MalformedInputError(
                "SourceLink.copies_version requires a copied evidence item"
            )
