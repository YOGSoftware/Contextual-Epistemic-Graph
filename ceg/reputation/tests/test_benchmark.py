from __future__ import annotations

import importlib.util
from pathlib import Path


def test_benchmark_smoke_contract() -> None:
    path = Path(__file__).parents[1] / "benchmarks" / "benchmark_reputation.py"
    spec = importlib.util.spec_from_file_location("benchmark_reputation", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = module.run(cases=1, repetitions=1, bootstrap_samples=20)
    assert result["contract_passed"] == result["contract_total"] == 7
    assert result["numeric_estimates_emitted"] == 0
    assert result["undetected_coordination_scenarios"] == 1
