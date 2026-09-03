"""Idempotent, preconditioned mutation DTOs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum

from core import Id, MalformedInputError, ProvenanceRef, Version

from ._validation import validate_text
from .auth import APIAction, AuthorizationPort, Principal, authorize
from .dto import JSONObject, ResourceRevision, _json_document

__all__ = [
    "MutationKind",
    "MutationRequest",
    "Precondition",
    "authorize_mutation",
    "mutation_fingerprint",
]


class MutationKind(Enum):
    CREATE = "create"
    UPDATE = "update"


@dataclass(frozen=True)
class Precondition:
    must_be_absent: bool
    expected_version: Version | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.must_be_absent, bool):
            raise MalformedInputError("Precondition.must_be_absent must be bool")
        if self.must_be_absent == (self.expected_version is not None):
            raise MalformedInputError(
                "Precondition must require absence or one expected version"
            )
        if self.expected_version is not None and not isinstance(
            self.expected_version, Version
        ):
            raise MalformedInputError(
                "Precondition.expected_version must be a Version or None"
            )


@dataclass(frozen=True)
class MutationRequest:
    schema_version: Version
    kind: MutationKind
    resource: Id
    principal: Principal
    idempotency_key: str
    precondition: Precondition
    fields: JSONObject
    context: ResourceRevision | None = None
    provenance: ProvenanceRef | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.schema_version, Version):
            raise MalformedInputError(
                "MutationRequest.schema_version must be a Version"
            )
        if not isinstance(self.kind, MutationKind):
            raise MalformedInputError("MutationRequest.kind must be a MutationKind")
        if not isinstance(self.resource, Id):
            raise MalformedInputError("MutationRequest.resource must be an Id")
        if not isinstance(self.principal, Principal):
            raise MalformedInputError("MutationRequest.principal must be a Principal")
        validate_text(
            self.idempotency_key,
            owner="MutationRequest.idempotency_key",
            limit=256,
        )
        if not isinstance(self.precondition, Precondition):
            raise MalformedInputError(
                "MutationRequest.precondition must be a Precondition"
            )
        if self.kind is MutationKind.CREATE and not self.precondition.must_be_absent:
            raise MalformedInputError("CREATE must require an absent resource")
        if self.kind is MutationKind.UPDATE and self.precondition.must_be_absent:
            raise MalformedInputError("UPDATE must pin an expected resource version")
        if not isinstance(self.fields, JSONObject):
            raise MalformedInputError("MutationRequest.fields must be a JSONObject")
        if self.context is not None and not isinstance(self.context, ResourceRevision):
            raise MalformedInputError(
                "MutationRequest.context must be a ResourceRevision or None"
            )
        if self.provenance is not None and not isinstance(
            self.provenance, ProvenanceRef
        ):
            raise MalformedInputError(
                "MutationRequest.provenance must be a ProvenanceRef or None"
            )


def _version_value(version: Version | None) -> object:
    if version is None:
        return None
    return [version.major, version.minor, version.patch, version.prerelease]


def mutation_fingerprint(request: MutationRequest) -> str:
    if not isinstance(request, MutationRequest):
        raise MalformedInputError("mutation_fingerprint requires a MutationRequest")
    payload = {
        "schema": _version_value(request.schema_version),
        "kind": request.kind.value,
        "resource": [request.resource.kind.value, request.resource.value],
        "principal": request.principal.subject,
        "idempotency_key": request.idempotency_key,
        "must_be_absent": request.precondition.must_be_absent,
        "expected_version": _version_value(request.precondition.expected_version),
        "fields": _json_document(request.fields),
        "context": (
            None
            if request.context is None
            else [
                request.context.id.kind.value,
                request.context.id.value,
                _version_value(request.context.version),
                request.context.provenance.record.value,
            ]
        ),
        "provenance": (request.provenance.record.value if request.provenance else None),
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def authorize_mutation(
    request: MutationRequest,
    authority: AuthorizationPort,
) -> None:
    if not isinstance(request, MutationRequest):
        raise MalformedInputError("request must be a MutationRequest")
    authorize(authority, request.principal, APIAction.MUTATE, request.resource)
