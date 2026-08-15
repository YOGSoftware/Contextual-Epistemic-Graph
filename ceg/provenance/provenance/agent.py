"""AgentRef: the PROV-O agent reference record.

An :class:`AgentRef` is an identified, versioned, provenance-bearing record of
an agent responsible for an activity or attributed with an entity. It carries
a stable :class:`Id` of kind ENTITY for the record itself, and an ``agent``
reference that must be a core :class:`Id` of kind AGENT. An optional
``label`` names the agent in human-readable form.
"""

from __future__ import annotations

from dataclasses import dataclass

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .record import ProvenanceRecord

__all__ = ["AgentRef"]

MAX_LABEL_LENGTH = 1_024


@dataclass(frozen=True, kw_only=True)
class AgentRef(ProvenanceRecord):
    agent: Id
    label: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.AGENT:
            raise MalformedInputError(
                f"AgentRef.id must be an AGENT-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.agent, Id):
            raise MalformedInputError(
                f"AgentRef.agent must be an Id, got {self.agent!r}"
            )
        if self.agent.kind is not IdKind.AGENT:
            raise MalformedInputError(
                f"AgentRef.agent must be an AGENT-kind Id, got {self.agent.kind}"
            )
        if self.label is not None and (
            not isinstance(self.label, str) or self.label == ""
        ):
            raise MalformedInputError(
                f"AgentRef.label must be a non-empty str or None, got {self.label!r}"
            )
        if self.label is not None and len(self.label) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"AgentRef.label exceeds {MAX_LABEL_LENGTH} chars")
