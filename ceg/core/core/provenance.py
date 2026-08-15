"""Minimal provenance reference for the CEG core module.

Core does not own lineage (that is the `provenance` module, PROV-O-aligned);
it owns a *reference* that every versioned result carries so lineage can be
followed. A :class:`ProvenanceRef` points to a provenance record Id.
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import MalformedInputError
from .ids import Id, IdKind

__all__ = ["ProvenanceRef"]


@dataclass(frozen=True)
class ProvenanceRef:
    """A reference to the provenance record that produced a result.

    The referenced record must be an Id of kind PROVENANCE, enforcing that
    results carry a real provenance anchor rather than an arbitrary label.
    """

    record: Id

    def __post_init__(self) -> None:
        if not isinstance(self.record, Id):
            raise MalformedInputError(
                f"ProvenanceRef.record must be an Id, got {self.record!r}"
            )
        if self.record.kind is not IdKind.PROVENANCE:
            raise MalformedInputError(
                f"ProvenanceRef must reference a PROVENANCE Id, got {self.record.kind}"
            )

    def __str__(self) -> str:
        return str(self.record)
