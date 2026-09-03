from __future__ import annotations

from benchmarks.benchmark_security import run


def test_benchmark_smoke_contract() -> None:
    result = run(2)
    assert result["dataset"] == "ceg-security-controls"
    assert result["license"] == "CC0-1.0"
    assert result["contract_pass_rate"] == 1.0
    assert all(result["checks"].values())
