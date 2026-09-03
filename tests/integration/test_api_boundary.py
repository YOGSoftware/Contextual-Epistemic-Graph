"""Context-to-API projection and exact external revision regression."""

from datetime import datetime, timezone

from api import (
    Cursor,
    CursorCodec,
    Field,
    JSONObject,
    ResourceRevision,
    SortDirection,
    project_resource,
    resource_document,
)
from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property

NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def test_context_projection_and_cursor_preserve_exact_domain_revision():
    vocabulary = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "api-reference-frame"),
        version=Version(2),
        provenance=provenance("api-vocabulary"),
        timestamp=NOW,
        label="reference frame",
    )
    context = Context(
        id=Id(IdKind.CONTEXT, "api-scoped-context"),
        version=Version(4),
        provenance=provenance("api-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(vocabulary, "declared-frame"),),
    )
    revision = ResourceRevision(context.id, context.version, context.provenance)
    dto = project_resource(
        context,
        schema_version=V1,
        fields=JSONObject(
            (
                Field("dimension_count", len(context.dimensions)),
                Field("label", "external context projection"),
            )
        ),
        context=revision,
        uncertainty="projection does not assert universal truth",
    )
    cursor = Cursor(
        schema_version=V1,
        collection="contexts",
        sort_key="updated_at,id",
        direction=SortDirection.ASCENDING,
        last=revision,
    )
    codec = CursorCodec(
        b"integration-cursor-secret-at-least-thirty-two-bytes",
        supported_schema_versions=(V1,),
    )

    assert dto.id == context.id
    assert dto.version == context.version
    assert dto.provenance == context.provenance
    assert dto.context == revision
    assert resource_document(dto)["context"] == {
        "id": {"kind": "context", "value": "api-scoped-context"},
        "version": {"major": 4, "minor": 0, "patch": 0, "prerelease": None},
        "provenance": {
            "kind": "provenance",
            "value": "api-context-source",
        },
    }
    assert codec.decode(codec.encode(cursor)) == cursor
