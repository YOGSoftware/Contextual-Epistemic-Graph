"""Authorization boundary for durable storage operations."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Protocol

from core import CoreError, MalformedInputError

__all__ = [
    "AuthorizationError",
    "AuthorizationPolicy",
    "Principal",
    "RoleAuthorizationPolicy",
    "StorageAction",
]


class AuthorizationError(CoreError):
    """The authenticated principal may not perform a storage operation."""


class StorageAction(Enum):
    READ = "read"
    APPEND = "append"
    SNAPSHOT = "snapshot"
    MIGRATE = "migrate"
    ROLLBACK = "rollback"


@dataclass(frozen=True)
class Principal:
    """Authenticated storage caller; authentication itself is upstream."""

    id: str
    roles: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id:
            raise MalformedInputError("Principal.id must be a non-empty str")
        if not isinstance(self.roles, tuple) or not all(
            isinstance(role, str) and role for role in self.roles
        ):
            raise MalformedInputError("Principal.roles must contain non-empty strings")


class AuthorizationPolicy(Protocol):
    def authorize(self, principal: Principal, action: StorageAction) -> None: ...


@dataclass(frozen=True)
class RoleAuthorizationPolicy:
    """Small deny-by-default role policy suitable for adapter boundaries."""

    grants: Mapping[str, frozenset[StorageAction]]

    def __post_init__(self) -> None:
        normalized = {role: frozenset(actions) for role, actions in self.grants.items()}
        if any(not isinstance(role, str) or not role for role in normalized):
            raise MalformedInputError("authorization role names must be non-empty")
        if any(
            not all(isinstance(action, StorageAction) for action in actions)
            for actions in normalized.values()
        ):
            raise MalformedInputError("authorization grants contain an invalid action")
        object.__setattr__(self, "grants", MappingProxyType(normalized))

    def authorize(self, principal: Principal, action: StorageAction) -> None:
        if not isinstance(principal, Principal) or not isinstance(
            action, StorageAction
        ):
            raise MalformedInputError("authorization requires a principal and action")
        allowed = any(action in self.grants.get(role, ()) for role in principal.roles)
        if not allowed:
            raise AuthorizationError(
                f"principal {principal.id!r} is not authorized for {action.value}"
            )
