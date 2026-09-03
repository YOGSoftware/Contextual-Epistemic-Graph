from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from datetime import datetime

import pytest
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version

from api import (
    EpistemicDTO,
    Field,
    JSONObject,
    ResourceDTO,
    ResourceLink,
    ResourceRevision,
    project_resource,
    resource_document,
)

from .conftest import NOW, V1, FakeResource, provenance, revision


def test_project_resource_preserves_exact_boundary(
    resource: FakeResource,
    fields: JSONObject,
) -> None:
    context = ResourceRevision(
        Id(IdKind.CONTEXT, "scope"),
        Version(3),
        provenance("scope-source"),
    )
    epistemic = EpistemicDTO(
        state="unresolved",
        method="ceg.validation.procedural-v1",
        method_version=V1,
        context=context,
        representation=JSONObject((Field("outcome", "contested"),)),
        uncertainty="reviewers disagree",
    )
    link = ResourceLink("context", context)
    result = project_resource(
        resource,
        schema_version=V1,
        fields=fields,
        context=context,
        epistemic=epistemic,
        uncertainty="external representation preserves unresolved status",
        links=(link,),
    )

    assert result.id is resource.id
    assert result.version is resource.version
    assert result.provenance is resource.provenance
    assert result.context is context
    assert result.epistemic is epistemic
    assert result.links == (link,)


def test_resource_document_is_json_compatible_copy(
    resource: FakeResource,
    fields: JSONObject,
) -> None:
    dto = project_resource(resource, schema_version=V1, fields=fields)
    document = resource_document(dto)

    assert document["id"] == {"kind": "claim", "value": "external-claim"}
    assert document["version"] == {
        "major": 4,
        "minor": 0,
        "patch": 0,
        "prerelease": None,
    }
    document["id"] = "mutated"
    assert dto.id == resource.id


def test_unknown_epistemic_state_is_valid_and_method_scoped() -> None:
    epistemic = EpistemicDTO(
        state="unknown",
        method="ceg.api.explicit-state-v1",
        method_version=V1,
        uncertainty="insufficient information",
    )
    assert epistemic.state == "unknown"
    assert not hasattr(epistemic, "truth_score")


@pytest.mark.parametrize("name", ("truthScore", "truth_score", "TruthScore"))
def test_bare_universal_truth_score_is_rejected(
    resource: FakeResource,
    name: str,
) -> None:
    with pytest.raises(MalformedInputError, match="truthScore"):
        project_resource(
            resource,
            schema_version=V1,
            fields=JSONObject((Field(name, 0.9),)),
        )


def test_nested_truth_score_is_rejected(resource: FakeResource) -> None:
    fields = JSONObject((Field("nested", JSONObject((Field("truthScore", 1),))),))
    with pytest.raises(MalformedInputError, match="truthScore"):
        project_resource(resource, schema_version=V1, fields=fields)


def test_truth_score_nested_in_array_is_rejected(resource: FakeResource) -> None:
    fields = JSONObject(
        (
            Field(
                "items",
                (JSONObject((Field("truthScore", 1),)),),
            ),
        )
    )
    with pytest.raises(MalformedInputError, match="truthScore"):
        project_resource(resource, schema_version=V1, fields=fields)


def test_json_fields_are_immutable_sorted_unique_and_finite(
    fields: JSONObject,
) -> None:
    with pytest.raises(FrozenInstanceError):
        fields.fields = ()  # type: ignore[misc]
    with pytest.raises(MalformedInputError, match="sorted"):
        JSONObject((Field("z", 1), Field("a", 2)))
    with pytest.raises(MalformedInputError, match="sorted"):
        JSONObject((Field("a", 1), Field("a", 2)))
    with pytest.raises(MalformedInputError, match="finite"):
        Field("probability", float("nan"))


def test_mutable_or_excessively_deep_json_is_rejected() -> None:
    with pytest.raises(MalformedInputError, match="immutable JSON"):
        Field("unsafe", {"mutable": True})  # type: ignore[arg-type]
    nested: object = "leaf"
    for _ in range(18):
        nested = (nested,)
    with pytest.raises(ResourceLimitError, match="depth"):
        Field("deep", nested)  # type: ignore[arg-type]


def test_naive_timestamp_and_bad_projection_are_typed_failures(
    fields: JSONObject,
) -> None:
    naive = FakeResource(
        Id(IdKind.CLAIM, "naive"),
        V1,
        provenance("naive-source"),
        datetime(2026, 8, 31),
    )
    with pytest.raises(MalformedInputError, match="UTC"):
        project_resource(naive, schema_version=V1, fields=fields)
    with pytest.raises(MalformedInputError, match="DomainResource"):
        project_resource(object(), schema_version=V1, fields=fields)  # type: ignore[arg-type]


def test_resource_link_order_and_exact_revision_are_enforced(
    resource: FakeResource,
    fields: JSONObject,
) -> None:
    a = ResourceLink("a", revision("a"))
    b = ResourceLink("b", revision("b", Version(2)))
    dto = project_resource(
        resource,
        schema_version=V1,
        fields=fields,
        links=(a, b),
    )
    assert dto.links[1].target.version == Version(2)
    with pytest.raises(MalformedInputError, match="sorted"):
        replace(dto, links=(b, a))


def test_resource_constructor_rejects_wrong_envelope(fields: JSONObject) -> None:
    with pytest.raises(MalformedInputError, match="schema_version"):
        ResourceDTO(
            schema_version="1",  # type: ignore[arg-type]
            id=Id(IdKind.CLAIM, "bad"),
            version=V1,
            provenance=provenance("bad-source"),
            timestamp=NOW,
            fields=fields,
        )
