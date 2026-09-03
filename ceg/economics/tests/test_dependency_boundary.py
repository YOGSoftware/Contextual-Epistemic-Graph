from __future__ import annotations

import ast
from pathlib import Path


def test_production_imports_only_documented_upstream_modules() -> None:
    package = Path(__file__).parents[1] / "economics"
    allowed = {
        "__future__",
        "collections",
        "core",
        "dataclasses",
        "datetime",
        "enum",
        "hashlib",
        "provenance",
        "reputation",
        "typing",
        "unicodedata",
        "validation",
    }
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imports = {
            node.module.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            and node.level == 0
            and node.module is not None
        }
        imports.update(
            alias.name.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        )
        assert imports <= allowed, f"{path.name} imports {imports - allowed}"


def test_upstream_modules_do_not_import_economics() -> None:
    root = Path(__file__).parents[2]
    for module in ("core", "provenance", "validation", "reputation"):
        for path in (root / module / module).glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imported = {
                node.module.split(".")[0]
                for node in ast.walk(tree)
                if isinstance(node, ast.ImportFrom)
                and node.level == 0
                and node.module is not None
            }
            imported.update(
                alias.name.split(".")[0]
                for node in ast.walk(tree)
                if isinstance(node, ast.Import)
                for alias in node.names
            )
            assert "economics" not in imported, f"cycle introduced by {path}"


def test_production_does_not_import_benchmarks_or_tests() -> None:
    package = Path(__file__).parents[1] / "economics"
    for path in package.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "benchmarks" not in source
        assert "tests" not in source
