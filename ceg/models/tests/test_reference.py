"""Contract tests for the append-only, version-aware reference store."""

import pytest
from conftest import assumption_record, model_record, theory_record
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    StaleVersionError,
    Version,
)

from models import InMemoryModelStore, Model, ModelStore, Theory


def test_reference_store_satisfies_port_and_preserves_versions():
    store: ModelStore = InMemoryModelStore()
    first = model_record(version=Version(1))
    second = model_record(version=Version(2))

    store.append_model(first)
    store.append_model(second)

    assert store.model(first.id) is second
    assert store.model(first.id, Version(1)) is first
    assert store.models() == (first, second)


def test_store_preserves_assumptions_and_theories_as_owned_records():
    store = InMemoryModelStore()
    assumption = assumption_record()
    theory = theory_record()

    store.append_assumption(assumption)
    store.append_theory(theory)

    assert store.assumption(assumption.id) is assumption
    assert store.theory(theory.id) is theory
    assert store.model(theory.id) is theory
    assert store.assumptions() == (assumption,)
    assert store.theories() == (theory,)
    assert isinstance(store.models()[0], Theory)


def test_unknown_lookup_abstains_with_none():
    store = InMemoryModelStore()
    assert store.model(Id(IdKind.MODEL, "unknown")) is None
    assert store.assumption(Id(IdKind.ASSUMPTION, "unknown")) is None


def test_exact_replay_is_idempotent_even_with_new_timestamp():
    store = InMemoryModelStore()
    first = model_record()
    replay = Model(
        id=first.id,
        version=first.version,
        provenance=first.provenance,
        assumptions=first.assumptions,
        parameters=first.parameters,
        predictions=first.predictions,
        validity=first.validity,
        approximations=first.approximations,
        label=first.label,
        status=first.status,
    )
    assert replay.timestamp != first.timestamp

    assert store.append_model(first) is first
    assert store.append_model(replay) is first
    assert store.models() == (first,)


def test_same_identity_version_with_different_content_is_tampering():
    store = InMemoryModelStore()
    first = model_record()
    conflict = Model(
        id=first.id,
        version=first.version,
        provenance=first.provenance,
        assumptions=first.assumptions,
        parameters=("changed",),
        predictions=first.predictions,
        label=first.label,
    )
    store.append_model(first)
    with pytest.raises(AdversarialInputError):
        store.append_model(conflict)


def test_stale_append_and_record_category_change_are_rejected():
    store = InMemoryModelStore()
    store.append_model(model_record("m", version=Version(2)))
    with pytest.raises(StaleVersionError):
        store.append_model(model_record("m", version=Version(1)))

    other = InMemoryModelStore()
    other.append_model(model_record("shared", version=Version(1)))
    changed = theory_record("shared", version=Version(2))
    with pytest.raises(AdversarialInputError, match="record category"):
        other.append_theory(changed)


def test_store_rejects_wrong_append_lookup_and_version_types():
    store = InMemoryModelStore()
    with pytest.raises(MalformedInputError):
        store.append_model(object())  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        store.append_theory(model_record())  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError):
        store.model(Id(IdKind.CLAIM, "wrong"))
    with pytest.raises(MalformedInputError):
        store.model(Id(IdKind.MODEL, "m"), "1")  # type: ignore[arg-type]


def test_theory_query_abstains_for_plain_model():
    store = InMemoryModelStore()
    model = model_record()
    store.append_model(model)
    assert store.theory(model.id) is None
