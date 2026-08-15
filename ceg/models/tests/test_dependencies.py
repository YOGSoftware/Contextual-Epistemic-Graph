"""Dependency-boundary contract for the models package."""

from pathlib import Path

import models as models_pkg

PKG_DIR = Path(models_pkg.__file__).parent
ALLOWED_UPSTREAM = {"core", "ontology", "context"}
STDLIB = {
    "__future__",
    "dataclasses",
    "datetime",
    "enum",
    "hashlib",
    "math",
    "typing",
}


def _top_level_imports(path: Path) -> list[str]:
    names: list[str] = []
    for line in path.read_text().splitlines():
        stripped = line.strip()
        if stripped.startswith(("from .", "import .", "#")):
            continue
        if (
            stripped.startswith("from ")
            and " import " in stripped
            or stripped.startswith("import ")
        ):
            names.append(stripped.split()[1].split(".")[0])
    return names


def test_package_imports_only_allowed_upstream_or_stdlib():
    for path in sorted(PKG_DIR.glob("*.py")):
        for name in _top_level_imports(path):
            assert name in ALLOWED_UPSTREAM or name in STDLIB, (
                f"{path.name}: forbidden or undeclared import {name!r}"
            )
