"""Versioned asynchronous operation contract with deterministic transitions."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    StaleVersionError,
    Version,
)

from ._validation import validate_text, validate_utc
from .auth import APIAction, AuthorizationPort, Principal, authorize
from .dto import ResourceRevision
from .errors import APIError

__all__ = [
    "Operation",
    "OperationStatus",
    "start_operation",
    "transition_operation",
]


class OperationStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ABSTAINED = "abstained"


_TRANSITIONS = {
    OperationStatus.PENDING: frozenset(
        {OperationStatus.RUNNING, OperationStatus.FAILED, OperationStatus.ABSTAINED}
    ),
    OperationStatus.RUNNING: frozenset(
        {OperationStatus.SUCCEEDED, OperationStatus.FAILED, OperationStatus.ABSTAINED}
    ),
    OperationStatus.SUCCEEDED: frozenset(),
    OperationStatus.FAILED: frozenset(),
    OperationStatus.ABSTAINED: frozenset(),
}


@dataclass(frozen=True)
class Operation:
    id: Id
    version: Version
    schema_version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    status: OperationStatus
    target: ResourceRevision
    principal: Principal
    method: str
    method_version: Version
    result: ResourceRevision | None = None
    error: APIError | None = None
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id) or self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("Operation.id must be ACTIVITY-kind")
        for owner, value in (
            ("Operation.version", self.version),
            ("Operation.schema_version", self.schema_version),
            ("Operation.method_version", self.method_version),
        ):
            if not isinstance(value, Version):
                raise MalformedInputError(f"{owner} must be a Version")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError("Operation.provenance must be a ProvenanceRef")
        validate_utc(self.timestamp, owner="Operation.timestamp")
        if not isinstance(self.status, OperationStatus):
            raise MalformedInputError("Operation.status must be an OperationStatus")
        if not isinstance(self.target, ResourceRevision):
            raise MalformedInputError("Operation.target must be a ResourceRevision")
        if not isinstance(self.principal, Principal):
            raise MalformedInputError("Operation.principal must be a Principal")
        validate_text(self.method, owner="Operation.method", limit=256)
        if self.result is not None and not isinstance(self.result, ResourceRevision):
            raise MalformedInputError(
                "Operation.result must be a ResourceRevision or None"
            )
        if self.error is not None and not isinstance(self.error, APIError):
            raise MalformedInputError("Operation.error must be an APIError or None")
        if self.uncertainty is not None:
            validate_text(
                self.uncertainty,
                owner="Operation.uncertainty",
                limit=4_096,
            )
        if self.status in (OperationStatus.PENDING, OperationStatus.RUNNING):
            if self.result is not None or self.error is not None:
                raise MalformedInputError(
                    "non-terminal Operation cannot carry result or error"
                )
        elif self.status is OperationStatus.SUCCEEDED:
            if self.result is None or self.error is not None:
                raise MalformedInputError(
                    "SUCCEEDED Operation requires a result and no error"
                )
        elif self.status is OperationStatus.FAILED:
            if self.error is None or self.result is not None:
                raise MalformedInputError(
                    "FAILED Operation requires an error and no result"
                )
            if self.error.schema_version != self.schema_version:
                raise MalformedInputError(
                    "FAILED Operation error must use the operation schema version"
                )
        elif self.status is OperationStatus.ABSTAINED:
            if (
                self.result is not None
                or self.error is not None
                or not self.uncertainty
            ):
                raise MalformedInputError(
                    "ABSTAINED Operation requires uncertainty and no result/error"
                )


def start_operation(
    *,
    id: Id,
    version: Version,
    schema_version: Version,
    provenance: ProvenanceRef,
    timestamp: datetime,
    target: ResourceRevision,
    principal: Principal,
    method: str,
    method_version: Version,
    authority: AuthorizationPort,
) -> Operation:
    if not isinstance(target, ResourceRevision):
        raise MalformedInputError("target must be a ResourceRevision")
    authorize(authority, principal, APIAction.START_OPERATION, target.id)
    return Operation(
        id=id,
        version=version,
        schema_version=schema_version,
        provenance=provenance,
        timestamp=timestamp,
        status=OperationStatus.PENDING,
        target=target,
        principal=principal,
        method=method,
        method_version=method_version,
    )


def transition_operation(
    operation: Operation,
    status: OperationStatus,
    *,
    version: Version,
    provenance: ProvenanceRef,
    timestamp: datetime,
    actor: Principal,
    authority: AuthorizationPort,
    result: ResourceRevision | None = None,
    error: APIError | None = None,
    uncertainty: str | None = None,
) -> Operation:
    if not isinstance(operation, Operation):
        raise MalformedInputError("operation must be an Operation")
    if not isinstance(status, OperationStatus):
        raise MalformedInputError("status must be an OperationStatus")
    authorize(authority, actor, APIAction.TRANSITION_OPERATION, operation.id)
    if status not in _TRANSITIONS[operation.status]:
        raise MalformedInputError(
            f"invalid operation transition {operation.status.value} -> {status.value}"
        )
    if not isinstance(version, Version) or version <= operation.version:
        raise StaleVersionError("operation transition must use a newer version")
    if provenance == operation.provenance:
        raise MalformedInputError(
            "operation transition provenance must differ from the prior revision"
        )
    return Operation(
        id=operation.id,
        version=version,
        schema_version=operation.schema_version,
        provenance=provenance,
        timestamp=timestamp,
        status=status,
        target=operation.target,
        principal=operation.principal,
        method=operation.method,
        method_version=operation.method_version,
        result=result,
        error=error,
        uncertainty=uncertainty,
    )
