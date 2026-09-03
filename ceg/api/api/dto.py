"""Immutable, transport-neutral external resource contracts."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import datetime
from typing import Protocol, TypeAlias, Union

from core import Id, MalformedInputError, ProvenanceRef, ResourceLimitError, Version

from ._validation import (
    MAX_COLLECTION_ITEMS,
    MAX_JSON_DEPTH,
    validate_finite_number,
    validate_text,
    validate_utc,
)

__all__ = [
    "DomainResource",
    "EpistemicDTO",
    "Field",
    "JSONObject",
    "JSONValue",
    "ResourceDTO",
    "ResourceLink",
    "ResourceRevision",
    "project_resource",
    "resource_document",
]

JSONValue: TypeAlias = Union[
    bool,
    int,
    float,
    str,
    tuple["JSONValue", ...],
    "JSONObject",
    None,
]

MAX_FIELD_NAME = 128
MAX_RELATION_NAME = 128
MAX_METHOD_NAME = 256
MAX_UNCERTAINTY = 4_096
_FORBIDDEN_UNSCOPED_FIELDS = frozenset({"truthscore", "truth_score"})


def _validate_json(value: object, *, owner: str, depth: int = 0) -> None:
    if depth > MAX_JSON_DEPTH:
        raise ResourceLimitError(f"{owner} exceeds JSON depth {MAX_JSON_DEPTH}")
    if value is None or isinstance(value, bool) or isinstance(value, int):
        return
    if isinstance(value, float):
        validate_finite_number(value, owner=owner)
        return
    if isinstance(value, str):
        validate_text(value, owner=owner, allow_empty=True)
        return
    if isinstance(value, JSONObject):
        for field in value.fields:
            _validate_json(field.value, owner=f"{owner}.{field.name}", depth=depth + 1)
        return
    if isinstance(value, tuple):
        if len(value) > MAX_COLLECTION_ITEMS:
            raise ResourceLimitError(
                f"{owner} exceeds {MAX_COLLECTION_ITEMS} collection items"
            )
        for index, item in enumerate(value):
            _validate_json(item, owner=f"{owner}[{index}]", depth=depth + 1)
        return
    raise MalformedInputError(
        f"{owner} must use immutable JSON values, not {type(value).__name__}"
    )


@dataclass(frozen=True)
class Field:
    name: str
    value: JSONValue

    def __post_init__(self) -> None:
        validate_text(self.name, owner="Field.name", limit=MAX_FIELD_NAME)
        _validate_json(self.value, owner=f"Field[{self.name}]")


@dataclass(frozen=True)
class JSONObject:
    fields: tuple[Field, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.fields, tuple) or not all(
            isinstance(field, Field) for field in self.fields
        ):
            raise MalformedInputError("JSONObject.fields must be a tuple of Field")
        if len(self.fields) > MAX_COLLECTION_ITEMS:
            raise ResourceLimitError(
                f"JSONObject exceeds {MAX_COLLECTION_ITEMS} fields"
            )
        names = tuple(field.name for field in self.fields)
        if names != tuple(sorted(names)) or len(names) != len(set(names)):
            raise MalformedInputError(
                "JSONObject fields must be unique and sorted by name"
            )


@dataclass(frozen=True)
class ResourceRevision:
    id: Id
    version: Version
    provenance: ProvenanceRef

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("ResourceRevision.id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("ResourceRevision.version must be a Version")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError(
                "ResourceRevision.provenance must be a ProvenanceRef"
            )


@dataclass(frozen=True)
class ResourceLink:
    relation: str
    target: ResourceRevision

    def __post_init__(self) -> None:
        validate_text(
            self.relation,
            owner="ResourceLink.relation",
            limit=MAX_RELATION_NAME,
        )
        if not isinstance(self.target, ResourceRevision):
            raise MalformedInputError("ResourceLink.target must be a ResourceRevision")


@dataclass(frozen=True)
class EpistemicDTO:
    """Method-scoped epistemic representation, never a universal truth score."""

    state: str
    method: str
    method_version: Version
    context: ResourceRevision | None = None
    representation: JSONObject = dataclass_field(default_factory=JSONObject)
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        validate_text(self.state, owner="EpistemicDTO.state", limit=128)
        validate_text(
            self.method,
            owner="EpistemicDTO.method",
            limit=MAX_METHOD_NAME,
        )
        if not isinstance(self.method_version, Version):
            raise MalformedInputError("EpistemicDTO.method_version must be a Version")
        if self.context is not None and not isinstance(self.context, ResourceRevision):
            raise MalformedInputError(
                "EpistemicDTO.context must be a ResourceRevision or None"
            )
        if not isinstance(self.representation, JSONObject):
            raise MalformedInputError(
                "EpistemicDTO.representation must be a JSONObject"
            )
        if self.uncertainty is not None:
            validate_text(
                self.uncertainty,
                owner="EpistemicDTO.uncertainty",
                limit=MAX_UNCERTAINTY,
            )


def _contains_forbidden_field(value: JSONValue) -> bool:
    if isinstance(value, JSONObject):
        for field in value.fields:
            if field.name.casefold() in _FORBIDDEN_UNSCOPED_FIELDS:
                return True
            if _contains_forbidden_field(field.value):
                return True
    elif isinstance(value, tuple):
        return any(_contains_forbidden_field(item) for item in value)
    return False


@dataclass(frozen=True)
class ResourceDTO:
    schema_version: Version
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime
    fields: JSONObject
    context: ResourceRevision | None = None
    epistemic: EpistemicDTO | None = None
    uncertainty: str | None = None
    links: tuple[ResourceLink, ...] = ()

    def __post_init__(self) -> None:
        for owner, value in (
            ("ResourceDTO.schema_version", self.schema_version),
            ("ResourceDTO.version", self.version),
        ):
            if not isinstance(value, Version):
                raise MalformedInputError(f"{owner} must be a Version")
        if not isinstance(self.id, Id):
            raise MalformedInputError("ResourceDTO.id must be an Id")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError("ResourceDTO.provenance must be a ProvenanceRef")
        validate_utc(self.timestamp, owner="ResourceDTO.timestamp")
        if not isinstance(self.fields, JSONObject):
            raise MalformedInputError("ResourceDTO.fields must be a JSONObject")
        if _contains_forbidden_field(self.fields):
            raise MalformedInputError(
                "ResourceDTO must not expose a bare universal truthScore"
            )
        if self.context is not None and not isinstance(self.context, ResourceRevision):
            raise MalformedInputError(
                "ResourceDTO.context must be a ResourceRevision or None"
            )
        if self.epistemic is not None and not isinstance(self.epistemic, EpistemicDTO):
            raise MalformedInputError(
                "ResourceDTO.epistemic must be an EpistemicDTO or None"
            )
        if self.uncertainty is not None:
            validate_text(
                self.uncertainty,
                owner="ResourceDTO.uncertainty",
                limit=MAX_UNCERTAINTY,
            )
        if not isinstance(self.links, tuple) or not all(
            isinstance(link, ResourceLink) for link in self.links
        ):
            raise MalformedInputError(
                "ResourceDTO.links must be a tuple of ResourceLink"
            )
        if len(self.links) > MAX_COLLECTION_ITEMS:
            raise ResourceLimitError(
                f"ResourceDTO exceeds {MAX_COLLECTION_ITEMS} links"
            )
        keys = tuple((link.relation, str(link.target.id)) for link in self.links)
        if keys != tuple(sorted(keys)) or len(keys) != len(set(keys)):
            raise MalformedInputError(
                "ResourceDTO.links must be unique and canonically sorted"
            )


class DomainResource(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def version(self) -> Version: ...

    @property
    def provenance(self) -> ProvenanceRef: ...

    @property
    def timestamp(self) -> datetime: ...


def project_resource(
    value: DomainResource,
    *,
    schema_version: Version,
    fields: JSONObject,
    context: ResourceRevision | None = None,
    epistemic: EpistemicDTO | None = None,
    uncertainty: str | None = None,
    links: tuple[ResourceLink, ...] = (),
) -> ResourceDTO:
    """Project an application/domain result without guessing domain semantics."""

    try:
        identity = value.id
        version = value.version
        provenance = value.provenance
        timestamp = value.timestamp
    except AttributeError as exc:
        raise MalformedInputError(
            "value must implement the DomainResource contract"
        ) from exc
    return ResourceDTO(
        schema_version=schema_version,
        id=identity,
        version=version,
        provenance=provenance,
        timestamp=timestamp,
        fields=fields,
        context=context,
        epistemic=epistemic,
        uncertainty=uncertainty,
        links=links,
    )


def _version_document(version: Version) -> dict[str, object]:
    return {
        "major": version.major,
        "minor": version.minor,
        "patch": version.patch,
        "prerelease": version.prerelease,
    }


def _revision_document(revision: ResourceRevision) -> dict[str, object]:
    return {
        "id": {"kind": revision.id.kind.value, "value": revision.id.value},
        "version": _version_document(revision.version),
        "provenance": {
            "kind": revision.provenance.record.kind.value,
            "value": revision.provenance.record.value,
        },
    }


def _json_document(value: JSONValue) -> object:
    if isinstance(value, JSONObject):
        return {field.name: _json_document(field.value) for field in value.fields}
    if isinstance(value, tuple):
        return [_json_document(item) for item in value]
    return value


def resource_document(resource: ResourceDTO) -> dict[str, object]:
    """Return a JSON-compatible copy; mutating it cannot mutate the DTO."""

    if not isinstance(resource, ResourceDTO):
        raise MalformedInputError("resource_document requires a ResourceDTO")
    document: dict[str, object] = {
        "schema_version": _version_document(resource.schema_version),
        "id": {"kind": resource.id.kind.value, "value": resource.id.value},
        "version": _version_document(resource.version),
        "provenance": {
            "kind": resource.provenance.record.kind.value,
            "value": resource.provenance.record.value,
        },
        "timestamp": resource.timestamp.isoformat(),
        "fields": _json_document(resource.fields),
        "context": (_revision_document(resource.context) if resource.context else None),
        "uncertainty": resource.uncertainty,
        "links": [
            {"relation": link.relation, "target": _revision_document(link.target)}
            for link in resource.links
        ],
    }
    if resource.epistemic is None:
        document["epistemic"] = None
    else:
        document["epistemic"] = {
            "state": resource.epistemic.state,
            "method": resource.epistemic.method,
            "method_version": _version_document(resource.epistemic.method_version),
            "context": (
                _revision_document(resource.epistemic.context)
                if resource.epistemic.context
                else None
            ),
            "representation": _json_document(resource.epistemic.representation),
            "uncertainty": resource.epistemic.uncertainty,
        }
    return document
