"""AI-owned typed failures."""

from core import CoreError

__all__ = ["AuthorizationError"]


class AuthorizationError(CoreError):
    """The actor may not create an AI proposal for the requested task."""
