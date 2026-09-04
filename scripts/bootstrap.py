"""Create a source-checkout virtual environment for CEG's modular packages."""

from __future__ import annotations

import argparse
import subprocess
import sys
import venv
from pathlib import Path

MODULE_PATHS = (
    "ceg/core",
    "ceg/ontology",
    "ceg/provenance",
    "ceg/context",
    "ceg/evidence",
    "ceg/models",
    "ceg/graph",
    "ceg/storage",
    "ceg/reasoning",
    "ceg/reasoning/symbolic",
    "ceg/reasoning/probabilistic",
    "ceg/reasoning/argumentation",
    "ceg/retrieval",
    "ceg/novelty",
    "ceg/validation",
    "ceg/reputation",
    "ceg/ai",
    "ceg/api",
    "ceg/security",
    "ceg/economics",
    "ceg/governance",
)


def _venv_python(directory: Path) -> Path:
    return directory / (
        "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    )


def main() -> None:
    repository = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Create a CEG environment without installing local packages."
    )
    parser.add_argument(
        "--venv",
        type=Path,
        default=repository / ".venv",
        help="virtual-environment path (default: repository .venv)",
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="also install pinned test, type, and formatting tools",
    )
    args = parser.parse_args()
    environment = args.venv.resolve()
    venv.EnvBuilder(with_pip=True).create(environment)
    python = _venv_python(environment)
    purelib = subprocess.check_output(
        [
            str(python),
            "-c",
            "import sysconfig; print(sysconfig.get_paths()['purelib'])",
        ],
        text=True,
    ).strip()
    paths = (repository, *(repository / path for path in MODULE_PATHS))
    Path(purelib, "ceg-source-checkout.pth").write_text(
        "".join(f"{path}\n" for path in paths), encoding="utf-8"
    )
    if args.dev:
        subprocess.check_call(
            [
                str(python),
                "-m",
                "pip",
                "install",
                "-r",
                str(repository / "requirements-dev.txt"),
            ]
        )
    print(f"CEG environment ready: {environment}")
    print(f"Python: {python}")
    print(f"Try: {python} {repository / 'examples/01_quickstart.py'}")


if __name__ == "__main__":
    main()
