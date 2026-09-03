"""Validation-local typed workflow failures."""

from core import CoreError

__all__ = ["AuthorizationError", "InvalidTransitionError"]


class AuthorizationError(CoreError):
    """The actor is not authorized for the requested workflow transition."""


class InvalidTransitionError(CoreError):
    """A well-formed record cannot participate in the requested transition."""
