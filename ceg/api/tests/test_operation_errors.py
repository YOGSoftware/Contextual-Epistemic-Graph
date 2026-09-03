from __future__ import annotations

from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    StaleVersionError,
    UnsupportedSemanticsError,
    Version,
)

from api import (
    APIErrorCode,
    AuthorizationError,
    ConflictError,
    Operation,
    OperationStatus,
    Principal,
    RateLimitError,
    TemporaryDependencyError,
    error_from_exception,
    start_operation,
    transition_operation,
)

from .conftest import NOW, V1, Authority, provenance, revision


def operation(principal: Principal) -> Operation:
    return start_operation(
        id=Id(IdKind.ACTIVITY, "async-validation"),
        version=V1,
        schema_version=V1,
        provenance=provenance("operation-start"),
        timestamp=NOW,
        target=revision("operation-target", Version(3)),
        principal=principal,
        method="ceg.api.operation-v1",
        method_version=V1,
        authority=Authority(True),
    )


def test_operation_success_path_is_versioned_and_deterministic(
    principal: Principal,
) -> None:
    pending = operation(principal)
    running = transition_operation(
        pending,
        OperationStatus.RUNNING,
        version=Version(2),
        provenance=provenance("operation-running"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
    )
    succeeded = transition_operation(
        running,
        OperationStatus.SUCCEEDED,
        version=Version(3),
        provenance=provenance("operation-succeeded"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
        result=revision("operation-result", Version(8)),
    )
    assert pending.status is OperationStatus.PENDING
    assert running.id == pending.id
    assert succeeded.result is not None
    assert succeeded.result.version == Version(8)
    assert succeeded.target == pending.target


def test_operation_abstention_is_explicit_unknown(principal: Principal) -> None:
    result = transition_operation(
        operation(principal),
        OperationStatus.ABSTAINED,
        version=Version(2),
        provenance=provenance("operation-abstained"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
        uncertainty="application service could not resolve the request",
    )
    assert result.status is OperationStatus.ABSTAINED
    assert result.result is None


def test_failed_operation_carries_stable_error(principal: Principal) -> None:
    error = error_from_exception(
        UnsupportedSemanticsError("secret internal detail"),
        schema_version=V1,
        trace_id="trace-1",
    )
    result = transition_operation(
        operation(principal),
        OperationStatus.FAILED,
        version=Version(2),
        provenance=provenance("operation-failed"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
        error=error,
    )
    assert result.error is error
    assert "secret internal detail" not in error.message


def test_invalid_terminal_stale_and_reused_provenance_are_rejected(
    principal: Principal,
) -> None:
    pending = operation(principal)
    with pytest.raises(StaleVersionError):
        transition_operation(
            pending,
            OperationStatus.RUNNING,
            version=V1,
            provenance=provenance("new"),
            timestamp=NOW,
            actor=principal,
            authority=Authority(True),
        )
    with pytest.raises(MalformedInputError, match="provenance"):
        transition_operation(
            pending,
            OperationStatus.RUNNING,
            version=Version(2),
            provenance=pending.provenance,
            timestamp=NOW,
            actor=principal,
            authority=Authority(True),
        )
    abstained = transition_operation(
        pending,
        OperationStatus.ABSTAINED,
        version=Version(2),
        provenance=provenance("abstained"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
        uncertainty="unknown",
    )
    with pytest.raises(MalformedInputError, match="invalid operation"):
        transition_operation(
            abstained,
            OperationStatus.RUNNING,
            version=Version(3),
            provenance=provenance("restart"),
            timestamp=NOW,
            actor=principal,
            authority=Authority(True),
        )


def test_operation_authorization_and_constructor_coherence(
    principal: Principal,
) -> None:
    with pytest.raises(AuthorizationError):
        start_operation(
            id=Id(IdKind.ACTIVITY, "denied"),
            version=V1,
            schema_version=V1,
            provenance=provenance("denied"),
            timestamp=NOW,
            target=revision(),
            principal=principal,
            method="ceg.api.operation-v1",
            method_version=V1,
            authority=Authority(False),
        )
    with pytest.raises(MalformedInputError, match="non-terminal"):
        replace(operation(principal), result=revision("impossible"))
    with pytest.raises(MalformedInputError, match="target"):
        start_operation(
            id=Id(IdKind.ACTIVITY, "malformed-target"),
            version=V1,
            schema_version=V1,
            provenance=provenance("malformed-target"),
            timestamp=NOW,
            target=object(),  # type: ignore[arg-type]
            principal=principal,
            method="ceg.api.operation-v1",
            method_version=V1,
            authority=Authority(True),
        )


def test_failed_operation_error_schema_must_match(principal: Principal) -> None:
    error = error_from_exception(
        RuntimeError("internal"),
        schema_version=Version(2),
        trace_id="schema-mismatch",
    )
    with pytest.raises(MalformedInputError, match="schema version"):
        transition_operation(
            operation(principal),
            OperationStatus.FAILED,
            version=Version(2),
            provenance=provenance("schema-mismatch"),
            timestamp=NOW,
            actor=principal,
            authority=Authority(True),
            error=error,
        )


@pytest.mark.parametrize(
    ("error", "code", "retryable"),
    (
        (MalformedInputError("raw value"), APIErrorCode.MALFORMED_INPUT, False),
        (
            UnsupportedSemanticsError("raw semantic"),
            APIErrorCode.SEMANTIC_CONSTRAINT,
            False,
        ),
        (ConflictError("raw conflict"), APIErrorCode.CONFLICT, False),
        (StaleVersionError("raw stale"), APIErrorCode.CONFLICT, False),
        (AdversarialInputError("raw attack"), APIErrorCode.CONFLICT, False),
        (
            MissingProvenanceError("raw missing"),
            APIErrorCode.UNRESOLVED_REFERENCE,
            False,
        ),
        (ResourceLimitError("raw bound"), APIErrorCode.RESOURCE_LIMIT, False),
        (RateLimitError("raw rate"), APIErrorCode.RATE_LIMIT, True),
        (
            TemporaryDependencyError("raw outage"),
            APIErrorCode.TEMPORARY_DEPENDENCY,
            True,
        ),
        (RuntimeError("secret stack"), APIErrorCode.INTERNAL, False),
    ),
)
def test_error_mapping_is_stable_safe_and_retryable(
    error: Exception,
    code: APIErrorCode,
    retryable: bool,
) -> None:
    result = error_from_exception(
        error,
        schema_version=V1,
        trace_id="trace-safe",
    )
    assert result.code is code
    assert result.retryable is retryable
    assert str(error) not in result.message


def test_error_provenance_is_optional_before_resolution() -> None:
    early = error_from_exception(
        MalformedInputError("bad"), schema_version=V1, trace_id="early"
    )
    later = error_from_exception(
        MalformedInputError("bad"),
        schema_version=V1,
        trace_id="later",
        provenance=provenance("error-event"),
    )
    assert early.provenance is None
    assert later.provenance == provenance("error-event")
