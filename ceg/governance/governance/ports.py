"""Technology-neutral ports for governance workflows and histories."""

from __future__ import annotations

from typing import Protocol

from core import Id, Version
from provenance import AgentRef, ProvenanceAnchor

from .domain import (
    AppealRoute,
    Decision,
    GovernanceAction,
    PolicyVersion,
    Proposal,
    VoteRecord,
)

__all__ = [
    "AuthorizationPort",
    "GovernanceRecord",
    "GovernanceRepository",
    "ProvenanceResolver",
]

GovernanceRecord = PolicyVersion | Proposal | VoteRecord | Decision | AppealRoute


class AuthorizationPort(Protocol):
    def allows(self, actor: AgentRef, action: GovernanceAction, subject: Id) -> bool:
        """Return whether this exact actor may perform the action."""


class ProvenanceResolver(Protocol):
    def latest_anchor(self, key: Id) -> ProvenanceAnchor | None:
        """Resolve a stable provenance anchor, or return ``None``."""

    def agent(self, key: Id, version: Version) -> AgentRef | None:
        """Resolve an exact agent revision, or return ``None``."""


class GovernanceRepository(Protocol):
    def append(self, record: GovernanceRecord) -> None:
        """Append an immutable revision or accept an equal replay."""

    def get_exact(self, key: Id, version: Version) -> GovernanceRecord | None:
        """Return an exact revision, or ``None``."""

    def latest(self, key: Id) -> GovernanceRecord | None:
        """Return the newest recorded revision, or ``None``."""

    def history(self, key: Id) -> tuple[GovernanceRecord, ...]:
        """Return all revisions in ascending version order."""
