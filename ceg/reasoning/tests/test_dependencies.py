"""Import-boundary regression tests for all reasoning packages."""

import ast
from pathlib import Path

import argumentation
import probabilistic
import reasoning
import symbolic

FORBIDDEN = {
    "ai",
    "api",
    "economics",
    "governance",
    "novelty",
    "reputation",
    "retrieval",
    "security",
    "storage",
    "validation",
}

ALLOWED = {
    "argumentation": {"core", "context"},
    "probabilistic": {"core", "context", "evidence", "models"},
    "reasoning": {"core", "context", "symbolic", "probabilistic", "argumentation"},
    "symbolic": {"core", "graph", "context", "models"},
}


def imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(item.name.split(".")[0] for item in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_reasoning_packages_do_not_import_downstream_modules():
    packages = (argumentation, probabilistic, reasoning, symbolic)
    for package in packages:
        root = Path(package.__file__).parent
        for path in root.glob("*.py"):
            assert not imports(path).intersection(FORBIDDEN), path


def test_non_stdlib_dependencies_are_declared_upstream_or_sibling_packages():
    stdlib = {
        "__future__",
        "dataclasses",
        "datetime",
        "enum",
        "hashlib",
        "math",
    }
    packages = (argumentation, probabilistic, reasoning, symbolic)
    for package in packages:
        root = Path(package.__file__).parent
        allowed = ALLOWED[package.__name__]
        for path in root.glob("*.py"):
            assert imports(path) <= stdlib | allowed, path
