"""Technology-neutral append/version repository contract for security records."""

from __future__ import annotations

from typing import Protocol, TypeAlias

from core import Id, Version

from .domain import Control, Finding, Incident, RiskAcceptance, Threat

__all__ = ["SecurityRecord", "SecurityRepository"]

SecurityRecord: TypeAlias = Threat | Control | Finding | Incident | RiskAcceptance


class SecurityRepository(Protocol):
    def append(self, record: SecurityRecord) -> SecurityRecord: ...

    def exact(self, id: Id, version: Version) -> SecurityRecord | None: ...

    def latest(self, id: Id) -> SecurityRecord | None: ...

    def history(self, id: Id) -> tuple[SecurityRecord, ...]: ...
