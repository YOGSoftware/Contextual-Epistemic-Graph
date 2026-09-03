from __future__ import annotations

import ast
from pathlib import Path


def test_production_imports_only_core_and_stdlib() -> None:
    package = Path(__file__).parents[1] / "api"
    repository_modules = {
        "ai",
        "api",
        "context",
        "core",
        "economics",
        "evidence",
        "governance",
        "graph",
        "models",
        "novelty",
        "ontology",
        "provenance",
        "reasoning",
        "reputation",
        "retrieval",
        "storage",
        "validation",
    }
    imports: set[str] = set()
    for source in package.glob("*.py"):
        tree = ast.parse(source.read_text(), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imports.add(node.module.split(".")[0])
    assert imports & repository_modules == {"core"}
