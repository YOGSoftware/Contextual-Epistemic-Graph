"""Economics-specific typed failures."""

from core import CoreError

__all__ = ["AuthorizationError"]


class AuthorizationError(CoreError):
    """The exact actor revision is not allowed to perform a transition."""
