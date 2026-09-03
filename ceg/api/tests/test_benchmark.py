from __future__ import annotations

import json
from pathlib import Path

from benchmarks.benchmark_api import run


def test_fixture_metadata_and_smoke_contract() -> None:
    fixture = (
        Path(__file__).parents[1] / "benchmarks" / "fixtures" / "api_boundary_v1.json"
    )
    corpus = json.loads(fixture.read_text())
    assert corpus["dataset"] == "ceg-api-boundary"
    assert corpus["version"] == "1.0.0"
    assert corpus["license"] == "CC0-1.0"
    assert corpus["annotation_provenance"]
    result = run(cases=2, repetitions=3, bootstrap_samples=100)
    assert result["contract_passed"] == result["contract_total"] == 7
    semantic_accuracy = result["semantic_accuracy"]
    assert isinstance(semantic_accuracy, str)
    assert semantic_accuracy.startswith("not applicable")
