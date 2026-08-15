"""Dependency-boundary contract test for the context module.

The context module consumes only core (and may consume ontology, an allowed
upstream per docs/MODULE_MAP.md) and must not import downstream consumers,
economics, governance, storage adapters, API DTOs, research, notebooks, or
simulations. This scans the package source for non-relative import statements
and asserts they only name `core`, `ontology`, or stdlib modules.
"""

from pathlib import Path

import context as context_pkg

PKG_DIR = Path(context_pkg.__file__).parent

# Forbidden dependency roots per ceg/context/AGENTS.md and docs/MODULE_MAP.md.
FORBIDDEN = [
    "graph",
    "evidence",
    "models",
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
    "provenance",
    "notebook",
    "simulation",
]

# Allowed upstream modules (docs/MODULE_MAP.md: context consumes core, ontology).
ALLOWED_UPSTREAM = {"core", "ontology"}

# stdlib modules the context package may legitimately import.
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
        if s.startswith("from ") and " import " in s:
            # "from <module> import <names>" -> module is second token
            parts = s.split()
            if len(parts) >= 2:
                names.append(parts[1].split(".")[0])
        elif s.startswith("import ") and not s.startswith("import ."):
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
