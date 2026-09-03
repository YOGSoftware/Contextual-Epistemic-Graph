from __future__ import annotations

from benchmarks.benchmark_governance import CASES, evaluate_once, run_benchmark


def test_benchmark_corpus_and_contract() -> None:
    result = evaluate_once()
    assert result["cases"] == len(CASES) == 9
    assert result["passed"] == 9
    assert result["deferred"] == 9
    assert result["automatic_executions"] == 0
    assert result["known_capture_undetected"] == 2
    assert all(result["subgroups"].values())


def test_benchmark_smoke_is_reproducible() -> None:
    result = run_benchmark(iterations=2, repetitions=3)
    assert result["dataset"] == "ceg-governance-manual-ratification"
    assert result["dataset_version"] == "1.0.0"
    assert result["license"] == "CC0-1.0"
    assert result["seed"] == 27001
    assert result["checks_per_repetition"] == 18
    assert len(result["bootstrap_median_95_ci_seconds"]) == 2
    assert result["checks_per_second"] > 0
    assert result["peak_traced_bytes"] > 0
