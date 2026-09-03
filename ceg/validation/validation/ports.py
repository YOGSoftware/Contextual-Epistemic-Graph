"""Technology-neutral ports used by validation workflows."""

from __future__ import annotations

from typing import Protocol

from core import Id, Version
from provenance import AgentRef, ProvenanceAnchor

from .domain import (
    Appeal,
    Assignment,
    Outcome,
    Review,
    Submission,
    ValidationAction,
)

__all__ = [
    "AuthorizationPort",
    "ProvenanceResolver",
    "ValidationRecord",
    "ValidationRepository",
]

ValidationRecord = Submission | Assignment | Review | Outcome | Appeal


class AuthorizationPort(Protocol):
    """Application policy queried before every sensitive transition."""

    def allows(self, actor: AgentRef, action: ValidationAction, subject: Id) -> bool:
        """Return whether this exact actor revision may perform ``action``."""


class ProvenanceResolver(Protocol):
    """Narrow part of the provenance lineage port required at this boundary."""

    def latest_anchor(self, key: Id) -> ProvenanceAnchor | None:
        """Resolve a stable provenance-anchor identity, or return ``None``."""

    def agent(self, key: Id, version: Version) -> AgentRef | None:
        """Resolve an exact reviewer/actor identity revision, or return ``None``."""


class ValidationRepository(Protocol):
    """Append/exact/latest/history contract implemented by storage adapters."""

    def append(self, record: ValidationRecord) -> None:
        """Append a new immutable revision or accept an idempotent replay."""

    def get_exact(self, key: Id, version: Version) -> ValidationRecord | None:
        """Return an exact revision; ``None`` means it has not been recorded."""

    def latest(self, key: Id) -> ValidationRecord | None:
        """Return the newest recorded revision for a stable identity."""

    def history(self, key: Id) -> tuple[ValidationRecord, ...]:
        """Return immutable revisions in ascending version order."""
