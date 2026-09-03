from __future__ import annotations

from benchmarks.benchmark_economics import CASES, evaluate_once, run_benchmark


def test_benchmark_corpus_and_contract() -> None:
    result = evaluate_once()
    assert result["cases"] == len(CASES) == 8
    assert result["passed"] == 8
    assert result["abstentions"] == 8
    assert result["amounts_emitted"] == 0
    assert result["known_attacks_undetected"] == 2
    assert all(result["subgroups"].values())


def test_benchmark_smoke_is_reproducible() -> None:
    result = run_benchmark(iterations=2, repetitions=3)
    assert result["dataset"] == "ceg-economics-no-transfer-control"
    assert result["dataset_version"] == "1.0.0"
    assert result["license"] == "CC0-1.0"
    assert result["seed"] == 26001
    assert result["checks_per_repetition"] == 16
    assert len(result["bootstrap_median_95_ci_seconds"]) == 2
    assert result["checks_per_second"] > 0
    assert result["peak_traced_bytes"] > 0
