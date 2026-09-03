from __future__ import annotations

from dataclasses import replace
from typing import cast

import pytest
from core import Id, IdKind, MalformedInputError, Version

from api import (
    APIAction,
    AuthorizationError,
    AuthorizationPort,
    Field,
    JSONObject,
    MutationKind,
    MutationRequest,
    Precondition,
    Principal,
    authorize,
    authorize_mutation,
    mutation_fingerprint,
)

from .conftest import V1, Authority


def request(principal: Principal) -> MutationRequest:
    return MutationRequest(
        schema_version=V1,
        kind=MutationKind.CREATE,
        resource=Id(IdKind.CLAIM, "new-claim"),
        principal=principal,
        idempotency_key="client-operation-1",
        precondition=Precondition(must_be_absent=True),
        fields=JSONObject((Field("proposition", "A scoped claim"),)),
    )


def test_create_and_update_require_real_preconditions(principal: Principal) -> None:
    create = request(principal)
    update = replace(
        create,
        kind=MutationKind.UPDATE,
        precondition=Precondition(False, Version(4)),
    )
    assert create.precondition.must_be_absent
    assert update.precondition.expected_version == Version(4)
    with pytest.raises(MalformedInputError, match="CREATE"):
        replace(create, precondition=Precondition(False, Version(1)))
    with pytest.raises(MalformedInputError, match="UPDATE"):
        replace(update, precondition=Precondition(True))


def test_precondition_cannot_be_ambiguous_or_absent() -> None:
    with pytest.raises(MalformedInputError, match="absence or"):
        Precondition(False)
    with pytest.raises(MalformedInputError, match="absence or"):
        Precondition(True, Version(1))


def test_mutation_fingerprint_is_stable_and_binds_request(
    principal: Principal,
) -> None:
    value = request(principal)
    digest = mutation_fingerprint(value)
    assert digest == mutation_fingerprint(value)
    assert digest != mutation_fingerprint(
        replace(value, idempotency_key="client-operation-2")
    )
    assert digest != mutation_fingerprint(
        replace(value, fields=JSONObject((Field("proposition", "changed"),)))
    )


def test_authorization_is_injected_deny_by_default(principal: Principal) -> None:
    value = request(principal)
    authorize_mutation(value, Authority(True))
    with pytest.raises(AuthorizationError):
        authorize_mutation(value, Authority(False))


class NonBooleanAuthority:
    def allows(
        self,
        principal: Principal,
        action: APIAction,
        resource: Id | None,
    ) -> object:
        del principal, action, resource
        return "yes"


def test_malformed_authority_decision_is_rejected(principal: Principal) -> None:
    with pytest.raises(MalformedInputError, match="bool"):
        authorize_mutation(
            request(principal),
            cast(AuthorizationPort, NonBooleanAuthority()),
        )
    with pytest.raises(MalformedInputError, match="AuthorizationPort"):
        authorize_mutation(request(principal), cast(AuthorizationPort, object()))


def test_principal_scopes_are_canonical_and_untrusted() -> None:
    with pytest.raises(MalformedInputError, match="canonically sorted"):
        Principal("alice", ("write", "read"))
    with pytest.raises(MalformedInputError, match="control"):
        Principal("alice\nadmin", ())


def test_authorize_read_boundary(principal: Principal) -> None:
    authorize(
        Authority(True),
        principal,
        APIAction.READ,
        Id(IdKind.CLAIM, "read-me"),
    )
    with pytest.raises(AuthorizationError):
        authorize(
            Authority(False),
            principal,
            APIAction.READ,
            Id(IdKind.CLAIM, "read-me"),
        )


def test_idempotency_key_is_required_and_control_free(principal: Principal) -> None:
    value = request(principal)
    with pytest.raises(MalformedInputError, match="non-blank"):
        replace(value, idempotency_key=" ")
    with pytest.raises(MalformedInputError, match="control"):
        replace(value, idempotency_key="key\nforged")
