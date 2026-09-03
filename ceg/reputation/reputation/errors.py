"""Reputation-specific workflow failures."""

from core import CoreError

__all__ = ["AuthorizationError"]


class AuthorizationError(CoreError):
    """Raised when an actor may not perform a reputation transition."""
