"""Least-privilege authorization and reference-resolution ports."""

from __future__ import annotations

from enum import Enum
from typing import Protocol

from core import CoreError, Id, MalformedInputError, MissingProvenanceError

from .domain import RevisionRef

__all__ = [
    "AuthorizationError",
    "AuthorizationPort",
    "ReferenceResolver",
    "SecurityAction",
]


class SecurityAction(Enum):
    RECORD_INCIDENT = "record_incident"
    ACCEPT_RISK = "accept_risk"


class AuthorizationError(CoreError):
    """An exact actor revision lacks permission for a security transition."""


class AuthorizationPort(Protocol):
    def allows(
        self,
        actor: RevisionRef,
        action: SecurityAction,
        subject: Id,
    ) -> bool: ...


class ReferenceResolver(Protocol):
    def resolves(self, reference: RevisionRef) -> bool: ...


def authorize(
    authority: AuthorizationPort,
    actor: RevisionRef,
    action: SecurityAction,
    subject: Id,
) -> None:
    if not isinstance(actor, RevisionRef):
        raise MalformedInputError("actor must be a RevisionRef")
    if not isinstance(action, SecurityAction):
        raise MalformedInputError("action must be a SecurityAction")
    if not isinstance(subject, Id):
        raise MalformedInputError("subject must be an Id")
    allows = getattr(authority, "allows", None)
    if not callable(allows):
        raise MalformedInputError("authority must implement AuthorizationPort")
    decision = allows(actor, action, subject)
    if not isinstance(decision, bool):
        raise MalformedInputError("authorization decisions must be bool")
    if not decision:
        raise AuthorizationError(
            f"actor {actor.id} is not authorized for {action.value}"
        )


def require_resolved(
    resolver: ReferenceResolver,
    references: tuple[RevisionRef, ...],
) -> None:
    if not isinstance(references, tuple) or not all(
        isinstance(reference, RevisionRef) for reference in references
    ):
        raise MalformedInputError("references must be a tuple of RevisionRef")
    resolves = getattr(resolver, "resolves", None)
    if not callable(resolves):
        raise MalformedInputError("resolver must implement ReferenceResolver")
    for reference in references:
        result = resolves(reference)
        if not isinstance(result, bool):
            raise MalformedInputError("reference resolution decisions must be bool")
        if not result:
            raise MissingProvenanceError(
                f"exact reference {reference.id}@{reference.version} is unresolved"
            )
