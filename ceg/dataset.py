"""Loader for the small, documented CEG research-fixture format."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import DatasetFormatError
from .workbench import CEG, EvidenceBundle, ResearchClaim

__all__ = ["DatasetSummary", "load_dataset"]

MAX_DATASET_BYTES = 2_000_000
MAX_DATASET_CLAIMS = 1_000


def _mapping(value: object, where: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or not all(isinstance(key, str) for key in value):
        raise DatasetFormatError(f"{where} must be a JSON object with string keys.")
    return value


def _sequence(value: object, where: str) -> Sequence[Any]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise DatasetFormatError(f"{where} must be a JSON array.")
    return value


def _string(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DatasetFormatError(f"{where} must be non-empty text.")
    return value.strip()


def _optional_string(value: object, where: str) -> str | None:
    if value is None:
        return None
    return _string(value, where)


def _string_mapping(value: object, where: str) -> dict[str, str]:
    mapping = _mapping(value, where)
    return {
        _string(key, f"{where} key"): _string(item, f"{where}.{key}")
        for key, item in mapping.items()
    }


@dataclass(frozen=True)
class DatasetSummary:
    """Metadata and final claim revisions created by one fixture load."""

    dataset_id: str
    version: str
    license: str
    description: str
    claims: tuple[tuple[str, ResearchClaim], ...]
    evidence_count: int

    def claim(self, handle: str) -> ResearchClaim:
        """Return a loaded claim by its stable dataset-local handle."""

        for candidate, claim in self.claims:
            if candidate == handle:
                return claim
        raise KeyError(
            f"Unknown dataset claim handle {handle!r}; available handles: "
            + ", ".join(candidate for candidate, _ in self.claims)
        )

    def explain(self) -> str:
        return (
            f"Loaded {self.dataset_id}@{self.version}: {len(self.claims)} claims, "
            f"{self.evidence_count} evidence records; license={self.license}."
        )

    def __str__(self) -> str:
        return self.explain()


def load_dataset(ceg: CEG, path: str | Path) -> DatasetSummary:
    """Load a bounded JSON fixture using only public workbench operations.

    Dependencies and copied evidence use dataset-local handles. A copied
    evidence handle must occur earlier in the file, making source lineage
    deterministic and reviewable.
    """

    source = Path(path)
    try:
        if source.stat().st_size > MAX_DATASET_BYTES:
            raise DatasetFormatError(
                f"Dataset {source} exceeds {MAX_DATASET_BYTES} bytes. Split it "
                "into smaller, reviewable research fixtures."
            )
        raw = json.loads(source.read_text(encoding="utf-8"))
    except DatasetFormatError:
        raise
    except OSError as exc:
        raise DatasetFormatError(
            f"Cannot read dataset {source}: {exc}. Check the path and permissions."
        ) from exc
    except json.JSONDecodeError as exc:
        raise DatasetFormatError(
            f"Dataset {source} is not valid JSON at line {exc.lineno}, "
            f"column {exc.colno}: {exc.msg}."
        ) from exc

    document = _mapping(raw, "dataset")
    metadata = _mapping(document.get("metadata"), "dataset.metadata")
    dataset_id = _string(metadata.get("id"), "dataset.metadata.id")
    version = _string(metadata.get("version"), "dataset.metadata.version")
    license_name = _string(metadata.get("license"), "dataset.metadata.license")
    description = _string(metadata.get("description"), "dataset.metadata.description")

    entity_specs = _sequence(document.get("entities", ()), "dataset.entities")
    claim_specs = _sequence(document.get("claims"), "dataset.claims")
    if not claim_specs:
        raise DatasetFormatError("dataset.claims must contain at least one claim.")
    if len(claim_specs) > MAX_DATASET_CLAIMS:
        raise DatasetFormatError(
            f"dataset.claims exceeds the {MAX_DATASET_CLAIMS}-claim fixture limit."
        )

    handles: list[str] = []
    evidence_handles: set[str] = set()
    for index, untyped in enumerate(claim_specs):
        spec = _mapping(untyped, f"dataset.claims[{index}]")
        handle = _string(spec.get("handle"), f"dataset.claims[{index}].handle")
        if handle in handles:
            raise DatasetFormatError(f"Duplicate claim handle {handle!r}.")
        handles.append(handle)
        _string(spec.get("subject"), f"claim {handle}.subject")
        _string(spec.get("predicate"), f"claim {handle}.predicate")
        _string(spec.get("object"), f"claim {handle}.object")
        context = spec.get("context")
        if context is not None:
            context_spec = _mapping(context, f"claim {handle}.context")
            dimensions = _string_mapping(
                context_spec.get("dimensions"),
                f"claim {handle}.context.dimensions",
            )
            if context_spec.get("definitions") is not None:
                definitions = _string_mapping(
                    context_spec.get("definitions"),
                    f"claim {handle}.context.definitions",
                )
                unknown_definitions = set(definitions) - set(dimensions)
                if unknown_definitions:
                    raise DatasetFormatError(
                        f"Claim {handle!r} defines absent context dimensions: "
                        + ", ".join(sorted(unknown_definitions))
                    )
        evidence = _sequence(spec.get("evidence", ()), f"claim {handle}.evidence")
        for evidence_index, untyped_evidence in enumerate(evidence):
            item = _mapping(
                untyped_evidence, f"claim {handle}.evidence[{evidence_index}]"
            )
            evidence_handle = _string(
                item.get("handle"), f"claim {handle} evidence handle"
            )
            if evidence_handle in evidence_handles:
                raise DatasetFormatError(
                    f"Duplicate evidence handle {evidence_handle!r}."
                )
            _string(item.get("source"), f"claim {handle} evidence source")
            _string(item.get("observation"), f"claim {handle} observation")
            direction = _optional_string(item.get("direction"), "evidence direction")
            if direction not in (None, "support", "weaken", "neutral"):
                raise DatasetFormatError(
                    f"Evidence {evidence_handle!r} has unknown direction "
                    f"{direction!r}; use support, weaken, neutral, or null."
                )
            copied_handle = _optional_string(
                item.get("copies"), "copied evidence handle"
            )
            if copied_handle is not None and copied_handle not in evidence_handles:
                raise DatasetFormatError(
                    f"Evidence {evidence_handle!r} copies unknown or forward "
                    f"handle {copied_handle!r}."
                )
            evidence_handles.add(evidence_handle)
        for dependency in _sequence(
            spec.get("depends_on", ()), f"claim {handle}.depends_on"
        ):
            dependency_handle = _string(dependency, f"claim {handle} dependency")
            if dependency_handle not in handles:
                raise DatasetFormatError(
                    f"Claim {handle!r} depends on unknown or forward handle "
                    f"{dependency_handle!r}. Put dependencies earlier in the file."
                )

    for index, untyped in enumerate(entity_specs):
        entity = _mapping(untyped, f"dataset.entities[{index}]")
        ceg.create_entity(
            _string(entity.get("label"), f"dataset.entities[{index}].label"),
            entity_id=_optional_string(
                entity.get("id"), f"dataset.entities[{index}].id"
            ),
            provenance_note=f"load {dataset_id}@{version}",
        )

    created: dict[str, ResearchClaim] = {}
    evidence_by_handle: dict[str, EvidenceBundle] = {}
    evidence_count = 0
    for index, untyped in enumerate(claim_specs):
        spec = _mapping(untyped, f"dataset.claims[{index}]")
        handle = _string(spec.get("handle"), f"dataset.claims[{index}].handle")
        claim = ceg.submit_claim(
            subject=_string(spec.get("subject"), f"claim {handle}.subject"),
            predicate=_string(spec.get("predicate"), f"claim {handle}.predicate"),
            object=_string(spec.get("object"), f"claim {handle}.object"),
            claim_id=_optional_string(spec.get("id"), f"claim {handle}.id"),
            provenance_note=f"load {dataset_id}@{version}: {handle}",
        )
        context = spec.get("context")
        if context is not None:
            context_spec = _mapping(context, f"claim {handle}.context")
            definitions_raw = context_spec.get("definitions")
            claim = ceg.add_context(
                claim,
                _string_mapping(
                    context_spec.get("dimensions"),
                    f"claim {handle}.context.dimensions",
                ),
                definitions=(
                    _string_mapping(
                        definitions_raw, f"claim {handle}.context.definitions"
                    )
                    if definitions_raw is not None
                    else None
                ),
                label=_optional_string(
                    context_spec.get("label"), f"claim {handle}.context.label"
                ),
                provenance_note=f"load {dataset_id}@{version}: context for {handle}",
            )
        for untyped_evidence in _sequence(
            spec.get("evidence", ()), f"claim {handle}.evidence"
        ):
            item = _mapping(untyped_evidence, f"claim {handle}.evidence item")
            evidence_handle = _string(
                item.get("handle"), f"claim {handle} evidence handle"
            )
            if evidence_handle in evidence_by_handle:
                raise DatasetFormatError(
                    f"Duplicate evidence handle {evidence_handle!r}."
                )
            copied_handle = _optional_string(
                item.get("copies"), f"claim {handle} copied evidence handle"
            )
            copied = None
            if copied_handle is not None:
                copied = evidence_by_handle.get(copied_handle)
                if copied is None:
                    raise DatasetFormatError(
                        f"Evidence {evidence_handle!r} copies unknown or forward "
                        f"handle {copied_handle!r}."
                    )
            bundle = ceg.add_evidence(
                claim,
                source=_string(item.get("source"), "evidence source"),
                observation=_string(item.get("observation"), "observation"),
                direction=_optional_string(item.get("direction"), "direction"),
                label=_optional_string(item.get("label"), "evidence label"),
                copies=copied,
                provenance_note=f"load {dataset_id}@{version}: evidence for {handle}",
            )
            evidence_by_handle[evidence_handle] = bundle
            evidence_count += 1
            claim = ceg.get_claim(claim)
        created[handle] = claim

    for index, untyped in enumerate(claim_specs):
        spec = _mapping(untyped, f"dataset.claims[{index}]")
        handle = handles[index]
        for dependency in _sequence(
            spec.get("depends_on", ()), f"claim {handle}.depends_on"
        ):
            created[handle] = ceg.link_claims(
                created[handle],
                created[_string(dependency, f"claim {handle} dependency")],
                provenance_note=f"load {dataset_id}@{version}: dependency for {handle}",
            )

    return DatasetSummary(
        dataset_id=dataset_id,
        version=version,
        license=license_name,
        description=description,
        claims=tuple((handle, ceg.get_claim(created[handle])) for handle in handles),
        evidence_count=evidence_count,
    )
