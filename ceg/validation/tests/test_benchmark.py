import importlib.util
import sys
from pathlib import Path


def test_benchmark_contract_and_metadata_smoke():
    path = Path(__file__).parents[1] / "benchmarks" / "benchmark_validation.py"
    spec = importlib.util.spec_from_file_location("validation_benchmark", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = module.run(cases=2, repetitions=2, bootstrap_samples=20)
    assert result["dataset"] == "ceg-validation-procedure"
    assert result["version"] == "1.0.0"
    assert result["license"] == "CC0-1.0"
    assert result["contract_passed"] == result["contract_total"] == 7
    assert result["abstaining_scenarios"] == 2
    assert result["undetected_collusion_scenarios"] == 1
    assert 0.0 <= result["brier_score"] <= 1.0
