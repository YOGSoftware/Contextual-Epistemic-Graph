"""Shared benchmark fixture/version/checksum contract tests."""

import json
from pathlib import Path

import pytest

from benchmarks import FIXTURE_SCHEMA_VERSION, load_corpus, load_manifest
from benchmarks.fixture_contract import FixtureContractError

FIXTURE_ROOT = Path(__file__).parents[2] / "benchmarks" / "fixtures"


def test_manifest_loads_checksum_pinned_versioned_corpora():
    corpora = load_manifest(FIXTURE_ROOT / "manifest.json")
    assert tuple(corpus.metadata.module for corpus in corpora) == (
        "context",
        "models",
        "evidence",
        "graph",
        "retrieval",
        "novelty",
    )
    assert all(corpus.schema_version == FIXTURE_SCHEMA_VERSION for corpus in corpora)
    assert tuple(corpus.metadata.version for corpus in corpora) == (
        "1.0.0",
        "1.0.0",
        "1.0.0",
        "1.0.0",
        "1.0.0",
        "1.1.0",
    )
    assert all(corpus.metadata.license == "CC0-1.0" for corpus in corpora)
    assert all(corpus.metadata.annotation_provenance for corpus in corpora)
    assert all(corpus.metadata.split_name == "benchmark" for corpus in corpora)
    assert all(len(corpus.sha256) == 64 for corpus in corpora)
    assert sum(len(corpus.cases) for corpus in corpora) == 53


def test_fixture_values_are_deeply_immutable():
    corpus = load_corpus(FIXTURE_ROOT / "context_comparison_v1.json")
    with pytest.raises(TypeError):
        corpus.cases[0].inputs["left"] = {}  # type: ignore[index]
    left = corpus.cases[0].inputs["left"]
    with pytest.raises(TypeError):
        left["id"] = "changed"  # type: ignore[index]


def test_loader_rejects_unsupported_schema(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "future",
                "dataset": {},
                "cases": [],
            }
        )
    )
    with pytest.raises(FixtureContractError, match="unsupported fixture schema"):
        load_corpus(path)


def test_loader_rejects_case_module_drift(tmp_path):
    source = json.loads((FIXTURE_ROOT / "context_comparison_v1.json").read_text())
    source["cases"][0]["module"] = "graph"
    path = tmp_path / "bad-module.json"
    path.write_text(json.dumps(source))
    with pytest.raises(FixtureContractError, match="match dataset.module"):
        load_corpus(path)
