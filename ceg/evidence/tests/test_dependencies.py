"""Dependency-boundary regression tests for the evidence package."""

import ast
import sys
from pathlib import Path

import evidence as evidence_pkg

PKG_DIR = Path(evidence_pkg.__file__).parent
ALLOWED_UPSTREAM = {"core", "ontology", "provenance"}


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(item.name.split(".")[0] for item in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_package_imports_only_declared_upstream_or_stdlib():
    for path in sorted(PKG_DIR.glob("*.py")):
        undeclared = _imports(path) - ALLOWED_UPSTREAM - sys.stdlib_module_names
        assert not undeclared, f"{path.name}: undeclared imports {sorted(undeclared)!r}"


def test_package_does_not_import_downstream_or_storage_modules():
    forbidden = {
        "ai",
        "api",
        "economics",
        "governance",
        "graph",
        "models",
        "novelty",
        "reasoning",
        "reputation",
        "retrieval",
        "security",
        "storage",
        "validation",
    }
    for path in sorted(PKG_DIR.glob("*.py")):
        imported = _imports(path).intersection(forbidden)
        assert not imported, f"{path.name}: forbidden imports {sorted(imported)!r}"
