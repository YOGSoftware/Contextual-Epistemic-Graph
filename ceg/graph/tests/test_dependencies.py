"""Dependency-boundary contract test for the graph module.

The graph module consumes only core and ontology (allowed upstream per
docs/MODULE_MAP.md) and must not import downstream consumers, economics,
governance, storage adapters, API DTOs, research, notebooks, or simulations.
This scans the package source for non-relative import statements and asserts
they only name `core`, `ontology`, or stdlib modules.
"""

from pathlib import Path

import graph as graph_pkg

PKG_DIR = Path(graph_pkg.__file__).parent

# Forbidden dependency roots per ceg/graph/AGENTS.md and docs/MODULE_MAP.md.
FORBIDDEN = [
    "context",
    "evidence",
    "models",
    "provenance",
    "retrieval",
    "reasoning",
    "novelty",
    "validation",
    "reputation",
    "economics",
    "governance",
    "storage",
    "api",
    "ai",
    "security",
    "notebook",
    "simulation",
]

# Allowed upstream modules (docs/MODULE_MAP.md: graph consumes core, ontology).
ALLOWED_UPSTREAM = {"core", "ontology"}

# stdlib modules the graph package may legitimately import.
STDLIB = {
    "__future__",
    "builtins",
    "collections",
    "dataclasses",
    "datetime",
    "enum",
    "typing",
    "math",
    "time",
    "pathlib",
    "hashlib",
}


def _top_level_imports(path: Path) -> list[str]:
    """Extract the module names named in top-level (non-relative) import lines."""
    names: list[str] = []
    for line in path.read_text().splitlines():
        s = line.strip()
        if s.startswith(("from .", "import .")):
            continue
        if s.startswith("#"):
            continue
        if (
            s.startswith("from ")
            and " import " in s
            or s.startswith("import ")
            and not s.startswith("import .")
        ):
            parts = s.split()
            if len(parts) >= 2:
                names.append(parts[1].split(".")[0])
    return names


class TestDependencyBoundaries:
    def test_no_forbidden_imports_in_package(self):
        for path in sorted(PKG_DIR.glob("*.py")):
            for name in _top_level_imports(path):
                assert name not in FORBIDDEN, (
                    f"{path.name}: forbidden import of {name!r}"
                )

    def test_imports_are_upstream_or_stdlib_only(self):
        for path in sorted(PKG_DIR.glob("*.py")):
            for name in _top_level_imports(path):
                assert name in ALLOWED_UPSTREAM or name in STDLIB, (
                    f"{path.name}: non-upstream non-stdlib import {name!r}"
                )
