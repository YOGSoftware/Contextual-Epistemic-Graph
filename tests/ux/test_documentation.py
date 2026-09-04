from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).parents[2]


def test_required_user_documents_and_journeys_are_linked() -> None:
    required = (
        ROOT / "docs" / "QUICKSTART.md",
        ROOT / "docs" / "RESEARCHER_HANDBOOK.md",
        ROOT / "docs" / "DEVELOPER_HANDBOOK.md",
        ROOT / "docs" / "USER_EXPERIENCE_AUDIT.md",
    )
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    docs_index = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    for document in required:
        assert document.is_file()
        assert document.name in readme or document.name in docs_index
    for example in sorted((ROOT / "examples").glob("0[1-7]_*.py")):
        assert example.name in (ROOT / "examples" / "README.md").read_text(
            encoding="utf-8"
        )


def test_quickstart_uses_the_public_entry_point() -> None:
    quickstart = (ROOT / "docs" / "QUICKSTART.md").read_text(encoding="utf-8")
    assert "from ceg import CEG" in quickstart
    assert "scripts/bootstrap.py" in quickstart
    assert "examples/01_quickstart.py" in quickstart
