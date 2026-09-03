import ast
from pathlib import Path


def test_production_imports_only_foundation_and_declared_upstream_modules():
    package = Path(__file__).parents[1] / "validation"
    allowed = {
        "__future__",
        "collections",
        "core",
        "dataclasses",
        "datetime",
        "enum",
        "evidence",
        "hashlib",
        "math",
        "novelty",
        "provenance",
        "reasoning",
        "typing",
        "unicodedata",
    }
    forbidden = {
        "ai",
        "api",
        "benchmarks",
        "economics",
        "governance",
        "notebooks",
        "reputation",
        "research",
        "simulations",
        "storage",
    }
    seen = set()
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                seen.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                seen.add(node.module.split(".")[0])
    assert not seen.intersection(forbidden)
    assert seen.issubset(allowed)
