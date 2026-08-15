"""Typed failures for the CEG core module.

Core's failure modes (see ceg/core/AGENTS.md) are:

- malformed or incompatible inputs  -> MalformedInputError
- ambiguity                        -> AmbiguityError
- missing provenance               -> MissingProvenanceError
- unsupported semantics            -> UnsupportedSemanticsError
- stale versions                   -> StaleVersionError
- adversarial data                 -> AdversarialInputError
- resource limits                  -> ResourceLimitError

All are subclasses of :class:`CoreError`, so consumers may catch the base or
the specific type. Abstention is *not* an error: an unresolved epistemic state
(see epistemic.py) is a first-class valid result ("unknown is valid").
"""

__all__ = [
    "AdversarialInputError",
    "AmbiguityError",
    "CoreError",
    "MalformedInputError",
    "MissingProvenanceError",
    "ResourceLimitError",
    "StaleVersionError",
    "UnsupportedSemanticsError",
]


class CoreError(Exception):
    """Base class for typed failures raised by the core module."""


class MalformedInputError(CoreError):
    """Input does not meet the required shape (empty, out of range, etc.)."""


class AmbiguityError(CoreError):
    """Input is valid but ambiguous; it must be resolved before use."""


class MissingProvenanceError(CoreError):
    """A result that must carry provenance is missing it."""


class UnsupportedSemanticsError(CoreError):
    """The requested semantics are outside the supported domain."""


class StaleVersionError(CoreError):
    """An operation was attempted against an outdated version."""


class AdversarialInputError(CoreError):
    """Input is well-formed but hostile (e.g. injection or tampering)."""


class ResourceLimitError(CoreError):
    """Input exceeds a resource bound (length, size, cardinality)."""
