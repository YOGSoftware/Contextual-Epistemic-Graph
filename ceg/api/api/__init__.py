"""Transport-neutral external contracts for CEG application services.

The package owns DTOs, cursors, mutation and asynchronous-operation envelopes,
authorization boundaries, and stable error representations. It imports only
the canonical ``core`` value foundation and does not implement HTTP, storage,
or domain policy.
"""

from .auth import (
    APIAction,
    AuthorizationError,
    AuthorizationPort,
    Principal,
    authorize,
)
from .cursor import Cursor, CursorCodec, SortDirection
from .dto import (
    DomainResource,
    EpistemicDTO,
    Field,
    JSONObject,
    JSONValue,
    ResourceDTO,
    ResourceLink,
    ResourceRevision,
    project_resource,
    resource_document,
)
from .errors import (
    APIError,
    APIErrorCode,
    ConflictError,
    RateLimitError,
    TemporaryDependencyError,
    error_from_exception,
)
from .mutation import (
    MutationKind,
    MutationRequest,
    Precondition,
    authorize_mutation,
    mutation_fingerprint,
)
from .operation import (
    Operation,
    OperationStatus,
    start_operation,
    transition_operation,
)

__all__ = [
    "APIAction",
    "APIError",
    "APIErrorCode",
    "AuthorizationError",
    "AuthorizationPort",
    "ConflictError",
    "Cursor",
    "CursorCodec",
    "DomainResource",
    "EpistemicDTO",
    "Field",
    "JSONObject",
    "JSONValue",
    "MutationKind",
    "MutationRequest",
    "Operation",
    "OperationStatus",
    "Precondition",
    "Principal",
    "RateLimitError",
    "ResourceDTO",
    "ResourceLink",
    "ResourceRevision",
    "SortDirection",
    "TemporaryDependencyError",
    "authorize",
    "authorize_mutation",
    "error_from_exception",
    "mutation_fingerprint",
    "project_resource",
    "resource_document",
    "start_operation",
    "transition_operation",
]
