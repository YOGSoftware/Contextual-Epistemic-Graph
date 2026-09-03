from __future__ import annotations

import ast
from pathlib import Path


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def test_production_imports_only_documented_upstream_modules() -> None:
    package = Path(__file__).parents[1] / "governance"
    allowed = {
        "__future__",
        "collections",
        "core",
        "dataclasses",
        "datetime",
        "economics",
        "enum",
        "hashlib",
        "provenance",
        "reputation",
        "typing",
        "unicodedata",
        "validation",
    }
    for path in package.glob("*.py"):
        assert _imports(path) <= allowed, path


def test_upstream_modules_do_not_import_governance() -> None:
    root = Path(__file__).parents[2]
    for module in ("core", "provenance", "validation", "reputation", "economics"):
        for path in (root / module / module).glob("*.py"):
            assert "governance" not in _imports(path), path


def test_production_does_not_import_tests_benchmarks_or_storage() -> None:
    package = Path(__file__).parents[1] / "governance"
    for path in package.glob("*.py"):
        imports = _imports(path)
        assert not imports & {"benchmarks", "research", "simulations", "storage"}
