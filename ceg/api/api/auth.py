"""Least-privilege authorization boundary for API operations."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from core import CoreError, Id, MalformedInputError, ResourceLimitError

from ._validation import validate_text

__all__ = [
    "APIAction",
    "AuthorizationError",
    "AuthorizationPort",
    "Principal",
    "authorize",
]

MAX_SCOPES = 128


class APIAction(Enum):
    READ = "read"
    MUTATE = "mutate"
    START_OPERATION = "start_operation"
    TRANSITION_OPERATION = "transition_operation"


class AuthorizationError(CoreError):
    """The authenticated principal lacks the requested API permission."""


@dataclass(frozen=True)
class Principal:
    subject: str
    scopes: tuple[str, ...]

    def __post_init__(self) -> None:
        validate_text(self.subject, owner="Principal.subject", limit=512)
        if not isinstance(self.scopes, tuple) or not all(
            isinstance(scope, str) for scope in self.scopes
        ):
            raise MalformedInputError("Principal.scopes must be a tuple of strings")
        if len(self.scopes) > MAX_SCOPES:
            raise ResourceLimitError(f"Principal exceeds {MAX_SCOPES} scopes")
        for scope in self.scopes:
            validate_text(scope, owner="Principal.scope", limit=256)
        if self.scopes != tuple(sorted(set(self.scopes))):
            raise MalformedInputError(
                "Principal.scopes must be unique and canonically sorted"
            )


class AuthorizationPort(Protocol):
    def allows(
        self,
        principal: Principal,
        action: APIAction,
        resource: Id | None,
    ) -> bool: ...


def authorize(
    authority: AuthorizationPort,
    principal: Principal,
    action: APIAction,
    resource: Id | None,
) -> None:
    if not isinstance(principal, Principal):
        raise MalformedInputError("principal must be a Principal")
    if not isinstance(action, APIAction):
        raise MalformedInputError("action must be an APIAction")
    if resource is not None and not isinstance(resource, Id):
        raise MalformedInputError("resource must be an Id or None")
    allows = getattr(authority, "allows", None)
    if not callable(allows):
        raise MalformedInputError("authority must implement AuthorizationPort")
    decision = allows(principal, action, resource)
    if not isinstance(decision, bool):
        raise MalformedInputError("authorization decisions must be bool")
    if not decision:
        raise AuthorizationError(
            f"principal {principal.subject!r} is not authorized for {action.value}"
        )
