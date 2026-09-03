"""Technology-neutral ports for reputation workflows and histories."""

from __future__ import annotations

from typing import Protocol

from core import Id, Version
from provenance import AgentRef, ProvenanceAnchor

from .domain import (
    DomainProfile,
    ReliabilityEstimate,
    ReputationAction,
    ReputationEvent,
)

__all__ = [
    "AuthorizationPort",
    "ProvenanceResolver",
    "ReputationRecord",
    "ReputationRepository",
]

ReputationRecord = ReputationEvent | DomainProfile | ReliabilityEstimate


class AuthorizationPort(Protocol):
    """Application policy consulted before each reputation transition."""

    def allows(self, actor: AgentRef, action: ReputationAction, subject: Id) -> bool:
        """Return whether this exact actor revision may perform ``action``."""


class ProvenanceResolver(Protocol):
    """Narrow lineage contract needed by the reputation boundary."""

    def latest_anchor(self, key: Id) -> ProvenanceAnchor | None:
        """Resolve a stable provenance anchor, or return ``None``."""

    def agent(self, key: Id, version: Version) -> AgentRef | None:
        """Resolve an exact actor/subject identity revision, or return ``None``."""


class ReputationRepository(Protocol):
    """Append/exact/latest/history contract for storage-owned adapters."""

    def append(self, record: ReputationRecord) -> None:
        """Append an immutable revision or accept an equal replay."""

    def get_exact(self, key: Id, version: Version) -> ReputationRecord | None:
        """Return an exact revision, or ``None`` when absent."""

    def latest(self, key: Id) -> ReputationRecord | None:
        """Return the newest recorded revision for a stable identity."""

    def history(self, key: Id) -> tuple[ReputationRecord, ...]:
        """Return revisions in ascending version order."""
