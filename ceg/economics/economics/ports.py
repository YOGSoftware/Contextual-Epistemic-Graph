"""Technology-neutral ports for economics workflows and histories."""

from __future__ import annotations

from typing import Protocol

from core import Id, Version
from provenance import AgentRef, ProvenanceAnchor

from .domain import (
    ContributionEvent,
    EconomicsAction,
    MechanismSpec,
    RewardProposal,
    SimulationResult,
)

__all__ = [
    "AuthorizationPort",
    "EconomicsRecord",
    "EconomicsRepository",
    "ProvenanceResolver",
]

EconomicsRecord = ContributionEvent | MechanismSpec | RewardProposal | SimulationResult


class AuthorizationPort(Protocol):
    """Application policy consulted before each economics transition."""

    def allows(self, actor: AgentRef, action: EconomicsAction, subject: Id) -> bool:
        """Return whether this exact actor revision may perform ``action``."""


class ProvenanceResolver(Protocol):
    """Narrow lineage contract required by the economics boundary."""

    def latest_anchor(self, key: Id) -> ProvenanceAnchor | None:
        """Resolve a stable provenance anchor, or return ``None``."""

    def agent(self, key: Id, version: Version) -> AgentRef | None:
        """Resolve an exact agent identity revision, or return ``None``."""


class EconomicsRepository(Protocol):
    """Append/exact/latest/history contract for storage-owned adapters."""

    def append(self, record: EconomicsRecord) -> None:
        """Append an immutable revision or accept an equal replay."""

    def get_exact(self, key: Id, version: Version) -> EconomicsRecord | None:
        """Return an exact revision, or ``None`` when absent."""

    def latest(self, key: Id) -> EconomicsRecord | None:
        """Return the newest recorded revision for a stable identity."""

    def history(self, key: Id) -> tuple[EconomicsRecord, ...]:
        """Return revisions in ascending version order."""
