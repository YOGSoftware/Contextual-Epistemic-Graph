"""Production dependency and public API boundary checks."""

import ast
from pathlib import Path

from novelty import (
    Candidate,
    Comparison,
    NoveltyActivity,
    NoveltyAssessment,
    NoveltyAssessmentRepository,
    assess_novelty,
    compare,
)


def test_public_contract_exports_owned_records_commands_and_port():
    assert Candidate.__module__ == "novelty.candidate"
    assert Comparison.__module__ == "novelty.comparison"
    assert NoveltyActivity.__module__ == "novelty.classify"
    assert NoveltyAssessment.__module__ == "novelty.classify"
    assert callable(compare) and callable(assess_novelty)
    assert NoveltyAssessmentRepository.__module__ == "novelty.port"


def test_production_imports_only_core_context_and_siblings():
    package = Path(__file__).parents[1] / "novelty"
    forbidden = {
        "ai",
        "api",
        "benchmarks",
        "economics",
        "governance",
        "notebooks",
        "research",
        "simulations",
        "storage",
        "validation",
    }
    observed: set[str] = set()
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                observed.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                observed.add(node.module.split(".")[0])
    assert observed.isdisjoint(forbidden)
