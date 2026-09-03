"""Technology-neutral ports owned by the AI module."""

from __future__ import annotations

from typing import Protocol, TypeAlias

from core import Id, Version

from .domain import (
    AIAction,
    AIProposal,
    CitationTrace,
    ModelRun,
    SafetyFinding,
)

__all__ = [
    "AIRecord",
    "AIRepository",
    "AuthorizationPort",
    "ProvenanceResolver",
]

AIRecord: TypeAlias = AIProposal | CitationTrace | ModelRun | SafetyFinding


class AuthorizationPort(Protocol):
    def allows(self, actor: Id, action: AIAction, subject: Id) -> bool: ...


class ProvenanceResolver(Protocol):
    def latest_anchor(self, id: Id) -> object | None: ...


class AIRepository(Protocol):
    def append(self, record: AIRecord) -> None: ...

    def get_exact(self, key: Id, version: Version) -> AIRecord | None: ...

    def latest(self, key: Id) -> AIRecord | None: ...

    def history(self, key: Id) -> tuple[AIRecord, ...]: ...
