"""Lossless coordinator for heterogeneous reasoning results."""

from __future__ import annotations

import hashlib

from core import AdversarialInputError, Id, IdKind, MalformedInputError

from .domain import (
    CompositeAssessment,
    CompositeStatus,
    MethodResult,
    ReasoningActivity,
    ReasoningPayload,
    ReasoningRequest,
    payload_kind,
)


def record_method_result(payload: ReasoningPayload) -> MethodResult:
    """Wrap a method result without altering its envelope or semantics."""

    kind = payload_kind(payload)
    digest = hashlib.sha256(
        repr((kind, payload.id, payload.version)).encode()
    ).hexdigest()
    return MethodResult(
        id=Id(IdKind.RESULT, f"method-result:{digest}"),
        version=payload.version,
        provenance=payload.provenance,
        timestamp=payload.timestamp,
        method=kind,
        target=payload.target,
        target_version=payload.target_version,
        context=payload.context,
        result=payload,
    )


def compose(
    request: ReasoningRequest,
    results: tuple[MethodResult, ...],
    activity: ReasoningActivity,
) -> CompositeAssessment:
    """Compose method records without deriving consensus or a truth scalar."""

    if not isinstance(request, ReasoningRequest):
        raise MalformedInputError("request must be a ReasoningRequest")
    if not isinstance(results, tuple) or not all(
        isinstance(item, MethodResult) for item in results
    ):
        raise MalformedInputError("results must be a tuple of MethodResult")
    if not isinstance(activity, ReasoningActivity):
        raise MalformedInputError("activity must be a ReasoningActivity")
    if activity.provenance in (request.provenance, request.context.provenance) or any(
        activity.provenance == result.provenance for result in results
    ):
        raise MalformedInputError(
            "composition activity provenance must be distinct from inputs"
        )
    methods = tuple(result.method for result in results)
    if len(set(methods)) != len(methods):
        raise AdversarialInputError(
            "multiple results for one requested method are ambiguous"
        )
    if any(method not in request.methods for method in methods):
        raise MalformedInputError("result method was not requested")
    for result in results:
        if (
            result.target != request.target
            or result.target_version != request.target_version
        ):
            raise MalformedInputError("result target revision does not match request")
        if result.context != request.context:
            raise MalformedInputError("result context does not match request")
    by_method = {result.method: result for result in results}
    ordered = tuple(
        by_method[method] for method in request.methods if method in by_method
    )
    missing = tuple(method for method in request.methods if method not in by_method)
    status = CompositeStatus.PARTIAL if missing else CompositeStatus.COMPLETE
    digest = hashlib.sha256(
        repr(
            (
                activity.id,
                activity.version,
                request.id,
                request.version,
                tuple(item.id for item in ordered),
            )
        ).encode()
    ).hexdigest()
    return CompositeAssessment(
        id=Id(IdKind.RESULT, f"composite-assessment:{digest}"),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        request=request.id,
        request_version=request.version,
        target=request.target,
        target_version=request.target_version,
        context=request.context,
        results=ordered,
        status=status,
        missing=missing,
        activity=activity.id,
        method=activity.method,
        uncertainty=(
            "one or more requested reasoning methods did not produce a result"
            if missing
            else None
        ),
    )
