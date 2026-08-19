"""Versioned, immutable JSON fixture contract shared by CEG benchmarks.

This package is external benchmark tooling. Production modules must never
import it (root AGENTS.md); benchmark evaluators may import production APIs.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

FIXTURE_SCHEMA_VERSION = "ceg.benchmark.fixture.v1"
MANIFEST_SCHEMA_VERSION = "ceg.benchmark.manifest.v1"
MAX_CASES = 10_000
MAX_TEXT = 4_096
_VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


class FixtureContractError(ValueError):
    """A fixture corpus or manifest violates the benchmark contract."""


def _mapping(value: object, owner: str) -> Mapping[str, Any]:
    if not isinstance(value, dict) or not all(isinstance(k, str) for k in value):
        raise FixtureContractError(f"{owner} must be a JSON object")
    return value


def _string(value: object, owner: str) -> str:
    if not isinstance(value, str) or not value or len(value) > MAX_TEXT:
        raise FixtureContractError(
            f"{owner} must be a non-empty string of at most {MAX_TEXT} characters"
        )
    return value


def _strings(value: object, owner: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise FixtureContractError(f"{owner} must be an array")
    result = tuple(_string(item, f"{owner}[]") for item in value)
    if len(set(result)) != len(result):
        raise FixtureContractError(f"{owner} must not contain duplicates")
    return result


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise FixtureContractError(f"unsupported JSON value {value!r}")


@dataclass(frozen=True)
class FixtureMetadata:
    dataset_id: str
    version: str
    module: str
    task: str
    license: str
    split_name: str
    split_method: str
    annotation_provenance: tuple[str, ...]


@dataclass(frozen=True)
class FixtureCase:
    case_id: str
    module: str
    operation: str
    subgroup: str
    inputs: Mapping[str, Any]
    expected: Mapping[str, Any]
    must_preserve: tuple[str, ...]
    tags: tuple[str, ...]


@dataclass(frozen=True)
class FixtureCorpus:
    schema_version: str
    metadata: FixtureMetadata
    cases: tuple[FixtureCase, ...]
    sha256: str
    path: Path


def load_corpus(
    path: str | Path, *, expected_module: str | None = None
) -> FixtureCorpus:
    """Load and validate one immutable fixture corpus."""

    corpus_path = Path(path)
    raw = corpus_path.read_bytes()
    try:
        document = _mapping(json.loads(raw), "corpus")
    except json.JSONDecodeError as exc:
        raise FixtureContractError(f"invalid JSON in {corpus_path}") from exc
    schema_version = _string(document.get("schema_version"), "schema_version")
    if schema_version != FIXTURE_SCHEMA_VERSION:
        raise FixtureContractError(
            f"unsupported fixture schema {schema_version!r}; "
            f"expected {FIXTURE_SCHEMA_VERSION!r}"
        )
    dataset = _mapping(document.get("dataset"), "dataset")
    split = _mapping(dataset.get("split"), "dataset.split")
    version = _string(dataset.get("version"), "dataset.version")
    if not _VERSION.fullmatch(version):
        raise FixtureContractError("dataset.version must be MAJOR.MINOR.PATCH")
    module = _string(dataset.get("module"), "dataset.module")
    if expected_module is not None and module != expected_module:
        raise FixtureContractError(
            f"dataset module {module!r} does not match {expected_module!r}"
        )
    metadata = FixtureMetadata(
        dataset_id=_string(dataset.get("id"), "dataset.id"),
        version=version,
        module=module,
        task=_string(dataset.get("task"), "dataset.task"),
        license=_string(dataset.get("license"), "dataset.license"),
        split_name=_string(split.get("name"), "dataset.split.name"),
        split_method=_string(split.get("method"), "dataset.split.method"),
        annotation_provenance=_strings(
            dataset.get("annotation_provenance"),
            "dataset.annotation_provenance",
        ),
    )
    raw_cases = document.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise FixtureContractError("cases must be a non-empty array")
    if len(raw_cases) > MAX_CASES:
        raise FixtureContractError(f"corpus exceeds {MAX_CASES} cases")
    cases: list[FixtureCase] = []
    for index, raw_case in enumerate(raw_cases):
        case = _mapping(raw_case, f"cases[{index}]")
        case_module = _string(case.get("module"), f"cases[{index}].module")
        if case_module != module:
            raise FixtureContractError(
                f"cases[{index}].module must match dataset.module"
            )
        inputs = _mapping(case.get("input"), f"cases[{index}].input")
        expected = _mapping(case.get("expected"), f"cases[{index}].expected")
        if "outcome" not in expected:
            raise FixtureContractError(f"cases[{index}].expected requires outcome")
        cases.append(
            FixtureCase(
                case_id=_string(case.get("id"), f"cases[{index}].id"),
                module=case_module,
                operation=_string(case.get("operation"), f"cases[{index}].operation"),
                subgroup=_string(case.get("subgroup"), f"cases[{index}].subgroup"),
                inputs=_freeze(dict(inputs)),
                expected=_freeze(dict(expected)),
                must_preserve=_strings(
                    case.get("must_preserve"), f"cases[{index}].must_preserve"
                ),
                tags=_strings(case.get("tags", []), f"cases[{index}].tags"),
            )
        )
    case_ids = tuple(case.case_id for case in cases)
    if len(set(case_ids)) != len(case_ids):
        raise FixtureContractError("case IDs must be unique within a corpus")
    return FixtureCorpus(
        schema_version=schema_version,
        metadata=metadata,
        cases=tuple(cases),
        sha256=hashlib.sha256(raw).hexdigest(),
        path=corpus_path,
    )


def load_manifest(path: str | Path) -> tuple[FixtureCorpus, ...]:
    """Load all corpora named by a checksum-pinned manifest."""

    manifest_path = Path(path)
    try:
        document = _mapping(json.loads(manifest_path.read_bytes()), "manifest")
    except json.JSONDecodeError as exc:
        raise FixtureContractError(f"invalid JSON in {manifest_path}") from exc
    if document.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise FixtureContractError("unsupported benchmark manifest schema")
    entries = document.get("datasets")
    if not isinstance(entries, list) or not entries:
        raise FixtureContractError("manifest.datasets must be a non-empty array")
    corpora: list[FixtureCorpus] = []
    for index, raw_entry in enumerate(entries):
        entry = _mapping(raw_entry, f"datasets[{index}]")
        filename = _string(entry.get("file"), f"datasets[{index}].file")
        if Path(filename).name != filename:
            raise FixtureContractError("manifest file names must not contain paths")
        corpus = load_corpus(
            manifest_path.parent / filename,
            expected_module=_string(entry.get("module"), f"datasets[{index}].module"),
        )
        if corpus.metadata.dataset_id != entry.get("id"):
            raise FixtureContractError("manifest dataset ID mismatch")
        if corpus.metadata.version != entry.get("version"):
            raise FixtureContractError("manifest dataset version mismatch")
        if corpus.sha256 != entry.get("sha256"):
            raise FixtureContractError(f"checksum mismatch for {filename}")
        corpora.append(corpus)
    ids = tuple(corpus.metadata.dataset_id for corpus in corpora)
    if len(set(ids)) != len(ids):
        raise FixtureContractError("manifest dataset IDs must be unique")
    return tuple(corpora)
