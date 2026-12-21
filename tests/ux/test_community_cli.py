from __future__ import annotations

import json
from pathlib import Path

import pytest

from ceg.community.__main__ import main
from ceg.community.packet import Packet

EXAMPLE = Path(__file__).parents[2] / "examples" / "data" / "odd_numbers.json"


def test_check_only_validates_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    database = tmp_path / "unused.sqlite3"
    for options in ([], ["--db", str(database)]):
        main([*options, "check", str(EXAMPLE)])
        assert json.loads(capsys.readouterr().out) == {
            "accepted": True,
            "case": Packet.read(EXAMPLE).case,
            "scope": "format only",
        }
    assert not database.exists()


def test_invalid_input_and_missing_db_are_user_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    packet = tmp_path / "invalid.json"
    packet.write_text('{"approved": true}', encoding="utf-8")
    for args in (["check", str(packet)], ["submit", "learner", str(EXAMPLE)]):
        with pytest.raises(SystemExit) as error:
            main(args)
        assert error.value.code == 2
        output = capsys.readouterr()
        assert not output.out and "error:" in output.err


@pytest.mark.parametrize(
    "args",
    [
        ["review", "case", "lee", "abstain", "Missing context"],
        ["check-value", "case", "lee", "source", "reason", "--useful"],
        ["check-value", "case", "lee", "source", "reason", "--independent"],
    ],
)
def test_no_implicit_attestations(tmp_path: Path, args: list[str]) -> None:
    database = tmp_path / "unused.sqlite3"
    with pytest.raises(SystemExit) as error:
        main(["--db", str(database), *args])
    assert error.value.code == 2
    assert not database.exists()


def test_steward_commands_share_a_persistent_case(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    options = ["--db", str(tmp_path / "class.sqlite3")]
    main([*options, "enroll", "lee", "student", "north"])
    assert json.loads(capsys.readouterr().out) == {"enrolled": "lee"}
    main([*options, "submit", "lee", str(EXAMPLE)])
    case = Packet.read(EXAMPLE).case
    assert json.loads(capsys.readouterr().out) == {"case": case}
    main([*options, "history", case])
    history = json.loads(capsys.readouterr().out)
    assert history and isinstance(history[0], dict)
