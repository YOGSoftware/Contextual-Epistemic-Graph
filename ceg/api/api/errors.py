"""Stable API error DTOs and safe typed-failure mapping."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from enum import Enum

from core import (
    AdversarialInputError,
    AmbiguityError,
    CoreError,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    StaleVersionError,
    UnsupportedSemanticsError,
    Version,
)

from ._validation import validate_text
from .auth import AuthorizationError
from .dto import JSONObject

__all__ = [
    "APIError",
    "APIErrorCode",
    "ConflictError",
    "RateLimitError",
    "TemporaryDependencyError",
    "error_from_exception",
]


class ConflictError(CoreError):
    """A write precondition or idempotency contract was violated."""


class RateLimitError(CoreError):
    """The caller exceeded an API policy limit and may retry later."""


class TemporaryDependencyError(CoreError):
    """An application dependency is temporarily unavailable."""


class APIErrorCode(Enum):
    MALFORMED_INPUT = "malformed_input"
    SEMANTIC_CONSTRAINT = "semantic_constraint"
    CONFLICT = "conflict"
    FORBIDDEN = "forbidden"
    UNRESOLVED_REFERENCE = "unresolved_reference"
    RESOURCE_LIMIT = "resource_limit"
    RATE_LIMIT = "rate_limit"
    TEMPORARY_DEPENDENCY = "temporary_dependency"
    INTERNAL = "internal"


_MESSAGES = {
    APIErrorCode.MALFORMED_INPUT: "The request is malformed.",
    APIErrorCode.SEMANTIC_CONSTRAINT: (
        "The request semantics are unsupported or ambiguous."
    ),
    APIErrorCode.CONFLICT: "The request conflicts with the current resource state.",
    APIErrorCode.FORBIDDEN: "The principal is not authorized for this operation.",
    APIErrorCode.UNRESOLVED_REFERENCE: "A required reference could not be resolved.",
    APIErrorCode.RESOURCE_LIMIT: "The request exceeds a resource bound.",
    APIErrorCode.RATE_LIMIT: "The caller has exceeded a rate limit.",
    APIErrorCode.TEMPORARY_DEPENDENCY: (
        "A required dependency is temporarily unavailable."
    ),
    APIErrorCode.INTERNAL: "An internal error occurred.",
}
_RETRYABLE = frozenset({APIErrorCode.RATE_LIMIT, APIErrorCode.TEMPORARY_DEPENDENCY})


@dataclass(frozen=True)
class APIError:
    schema_version: Version
    trace_id: str
    code: APIErrorCode
    message: str
    retryable: bool
    details: JSONObject = dataclass_field(default_factory=JSONObject)
    provenance: ProvenanceRef | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.schema_version, Version):
            raise MalformedInputError("APIError.schema_version must be a Version")
        validate_text(self.trace_id, owner="APIError.trace_id", limit=256)
        if not isinstance(self.code, APIErrorCode):
            raise MalformedInputError("APIError.code must be an APIErrorCode")
        validate_text(self.message, owner="APIError.message", limit=1_024)
        if self.message != _MESSAGES[self.code]:
            raise MalformedInputError("APIError.message must match its stable code")
        if not isinstance(self.retryable, bool) or self.retryable != (
            self.code in _RETRYABLE
        ):
            raise MalformedInputError(
                "APIError.retryable must follow the stable error-code contract"
            )
        if not isinstance(self.details, JSONObject):
            raise MalformedInputError("APIError.details must be a JSONObject")
        if self.provenance is not None and not isinstance(
            self.provenance, ProvenanceRef
        ):
            raise MalformedInputError(
                "APIError.provenance must be a ProvenanceRef or None"
            )


def _code_for(error: Exception) -> APIErrorCode:
    if isinstance(error, AuthorizationError):
        return APIErrorCode.FORBIDDEN
    if isinstance(error, MissingProvenanceError):
        return APIErrorCode.UNRESOLVED_REFERENCE
    if isinstance(error, RateLimitError):
        return APIErrorCode.RATE_LIMIT
    if isinstance(error, TemporaryDependencyError):
        return APIErrorCode.TEMPORARY_DEPENDENCY
    if isinstance(error, ResourceLimitError):
        return APIErrorCode.RESOURCE_LIMIT
    if isinstance(error, (ConflictError, StaleVersionError, AdversarialInputError)):
        return APIErrorCode.CONFLICT
    if isinstance(error, MalformedInputError):
        return APIErrorCode.MALFORMED_INPUT
    if isinstance(error, (AmbiguityError, UnsupportedSemanticsError, CoreError)):
        return APIErrorCode.SEMANTIC_CONSTRAINT
    return APIErrorCode.INTERNAL


def error_from_exception(
    error: Exception,
    *,
    schema_version: Version,
    trace_id: str,
    provenance: ProvenanceRef | None = None,
) -> APIError:
    if not isinstance(error, Exception):
        raise MalformedInputError("error must be an Exception")
    code = _code_for(error)
    return APIError(
        schema_version=schema_version,
        trace_id=trace_id,
        code=code,
        message=_MESSAGES[code],
        retryable=code in _RETRYABLE,
        provenance=provenance,
    )
