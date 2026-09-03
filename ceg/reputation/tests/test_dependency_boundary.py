from __future__ import annotations

import ast
from pathlib import Path


def test_production_imports_only_allowed_domain_dependencies() -> None:
    package = Path(__file__).parents[1] / "reputation"
    forbidden = {
        "api",
        "economics",
        "governance",
        "research",
        "simulations",
        "storage",
    }
    seen: set[str] = set()
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                seen.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                seen.add(node.module.split(".")[0])
    assert not seen & forbidden
