"""Contracts for lossless composition of heterogeneous reasoning results."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from context import Context
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from argumentation import Extension
from probabilistic import UpdateResult
from symbolic import EntailmentResult

from .object import ReasoningObject

MAX_METHODS = 16
MAX_METHOD_LENGTH = 256
ReasoningPayload = EntailmentResult | UpdateResult | Extension


class MethodKind(Enum):
    SYMBOLIC = "symbolic"
    PROBABILISTIC = "probabilistic"
    ARGUMENTATION = "argumentation"


def payload_kind(payload: ReasoningPayload) -> MethodKind:
    if isinstance(payload, EntailmentResult):
        return MethodKind.SYMBOLIC
    if isinstance(payload, UpdateResult):
        return MethodKind.PROBABILISTIC
    if isinstance(payload, Extension):
        return MethodKind.ARGUMENTATION
    raise MalformedInputError("unsupported reasoning payload")


@dataclass(frozen=True, kw_only=True)
class ReasoningRequest(ReasoningObject):
    target: Id
    target_version: Version
    context: Context
    methods: tuple[MethodKind, ...]

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.QUERY:
            raise MalformedInputError("ReasoningRequest.id must be QUERY-kind")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("ReasoningRequest.target must be CLAIM-kind")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("ReasoningRequest.target_version must be Version")
        if not isinstance(self.context, Context):
            raise MalformedInputError("ReasoningRequest.context must be Context")
        if (
            not isinstance(self.methods, tuple)
            or not self.methods
            or not all(isinstance(method, MethodKind) for method in self.methods)
        ):
            raise MalformedInputError(
                "ReasoningRequest.methods must be non-empty MethodKind values"
            )
        if len(self.methods) > MAX_METHODS:
            raise ResourceLimitError(f"ReasoningRequest exceeds {MAX_METHODS} methods")
        if len(set(self.methods)) != len(self.methods):
            raise MalformedInputError("ReasoningRequest.methods must be unique")


@dataclass(frozen=True, kw_only=True)
class MethodResult(ReasoningObject):
    method: MethodKind
    target: Id
    target_version: Version
    context: Context
    result: ReasoningPayload

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("MethodResult.id must be RESULT-kind")
        if (
            not isinstance(self.method, MethodKind)
            or payload_kind(self.result) is not self.method
        ):
            raise MalformedInputError("MethodResult.method must match its payload type")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("MethodResult.target must be CLAIM-kind")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("MethodResult.target_version must be Version")
        if not isinstance(self.context, Context):
            raise MalformedInputError("MethodResult.context must be Context")
        if (
            self.result.target != self.target
            or self.result.target_version != self.target_version
        ):
            raise MalformedInputError("MethodResult target revision must match payload")
        if self.result.context != self.context:
            raise MalformedInputError("MethodResult context must match payload context")
        if (
            self.version != self.result.version
            or self.provenance != self.result.provenance
            or self.timestamp != self.result.timestamp
        ):
            raise MalformedInputError(
                "MethodResult envelope must match payload envelope"
            )


@dataclass(frozen=True, kw_only=True)
class ReasoningActivity(ReasoningObject):
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("ReasoningActivity.id must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("ReasoningActivity.method must be non-empty")
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ReasoningActivity.method exceeds {MAX_METHOD_LENGTH}"
            )


class CompositeStatus(Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"


@dataclass(frozen=True, kw_only=True)
class CompositeAssessment(ReasoningObject):
    request: Id
    request_version: Version
    target: Id
    target_version: Version
    context: Context
    results: tuple[MethodResult, ...]
    status: CompositeStatus
    missing: tuple[MethodKind, ...]
    activity: Id
    method: str
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("CompositeAssessment.id must be RESULT-kind")
        if not isinstance(self.request, Id) or self.request.kind is not IdKind.QUERY:
            raise MalformedInputError("CompositeAssessment.request must be QUERY-kind")
        if not isinstance(self.request_version, Version):
            raise MalformedInputError(
                "CompositeAssessment.request_version must be Version"
            )
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("CompositeAssessment.target must be CLAIM-kind")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError(
                "CompositeAssessment.target_version must be Version"
            )
        if not isinstance(self.context, Context):
            raise MalformedInputError("CompositeAssessment.context must be Context")
        if not isinstance(self.results, tuple) or not all(
            isinstance(item, MethodResult) for item in self.results
        ):
            raise MalformedInputError("CompositeAssessment.results is malformed")
        if len(self.results) > MAX_METHODS:
            raise ResourceLimitError(
                f"CompositeAssessment exceeds {MAX_METHODS} results"
            )
        methods = tuple(item.method for item in self.results)
        if len(set(methods)) != len(methods):
            raise MalformedInputError(
                "CompositeAssessment result methods must be unique"
            )
        if any(
            item.target != self.target
            or item.target_version != self.target_version
            or item.context != self.context
            for item in self.results
        ):
            raise MalformedInputError(
                "CompositeAssessment results must match target/context"
            )
        if not isinstance(self.status, CompositeStatus):
            raise MalformedInputError("CompositeAssessment.status is malformed")
        if not isinstance(self.missing, tuple) or not all(
            isinstance(item, MethodKind) for item in self.missing
        ):
            raise MalformedInputError("CompositeAssessment.missing is malformed")
        if len(self.missing) > MAX_METHODS:
            raise ResourceLimitError(
                f"CompositeAssessment exceeds {MAX_METHODS} missing methods"
            )
        if len(set(self.missing)) != len(self.missing) or set(methods).intersection(
            self.missing
        ):
            raise MalformedInputError(
                "CompositeAssessment missing methods are inconsistent"
            )
        if self.status is CompositeStatus.COMPLETE and (
            self.missing or self.uncertainty is not None
        ):
            raise MalformedInputError(
                "COMPLETE cannot have missing methods or uncertainty"
            )
        if self.status is CompositeStatus.PARTIAL and (
            not self.missing or not self.uncertainty
        ):
            raise MalformedInputError(
                "PARTIAL requires missing methods and uncertainty"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "CompositeAssessment.activity must be ACTIVITY-kind"
            )
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("CompositeAssessment.method must be non-empty")
