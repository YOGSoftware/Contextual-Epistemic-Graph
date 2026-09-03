from __future__ import annotations

import ast
from pathlib import Path


def test_production_imports_only_stdlib_core_and_security() -> None:
    package = Path(__file__).parents[1] / "security"
    allowed = {"core", "security"}
    standard = {
        "__future__",
        "dataclasses",
        "datetime",
        "enum",
        "hashlib",
        "typing",
        "unicodedata",
    }
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {name.name.split(".")[0] for name in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                roots = {(node.module or "").split(".")[0]}
            else:
                continue
            assert roots <= allowed | standard, (path.name, roots)
