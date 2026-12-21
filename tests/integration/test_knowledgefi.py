"""Public intake, independent panels and reversible KnowledgeFi projections."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random

import pytest
from core import CoreError

from ceg import CEG, AnalysisStatus
from ceg.community import Assignment, Community, Packet

TOPIC = "mathematics"
SAMPLE = Packet.read(Path(__file__).parents[2] / "examples/data/odd_numbers.json")
WEEK = timedelta(days=7)


class Clock:
    now = datetime(2026, 1, 5, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def pilot(tmp_path: Path) -> tuple[Community, Clock]:
    clock = Clock()
    lab = Community(tmp_path / "class.sqlite3", clock=clock)
    lab.enroll("author", "student", "home", (TOPIC,))
    lab.enroll("mentor", "educator", "home", (TOPIC,))
    lab.enroll("bot", "ai", "home", (), sponsor="mentor")
    lab.enroll("other", "student", "outside", ("music",))
    lab.enroll("first", "student", "east", (TOPIC,))
    lab.enroll("second", "student", "west", (TOPIC,))
    lab.enroll("teacher", "educator", "north", (TOPIC,))
    return lab, clock


def panel(
    lab: Community, case: str, verdicts: tuple[str, str] = ("supports", "supports")
) -> Assignment:
    assignment = lab.assign(case)
    for reviewer, verdict in zip(assignment.reviewers, verdicts, strict=True):
        lab.review(
            case,
            reviewer,
            verdict,
            f"Evidence examined by {reviewer}",
            confidence=None if verdict == "abstain" else 0.73,
            independent=True,
        )
    return assignment


def check(
    lab: Community,
    case: str,
    assignment: Assignment,
    *,
    useful: bool = True,
    source: str = "Independent proof by induction",
) -> tuple[str, ...]:
    return lab.check_value(
        case,
        assignment.checker,
        source,
        "Checked the recurrence and assumptions",
        useful=useful,
        reviewers=assignment.reviewers,
        independent=True,
    )


def test_data_only_packet(tmp_path: Path) -> None:
    path = tmp_path / "packet.json"
    data = asdict(SAMPLE)
    for raw in [
        json.dumps({**data, "actor": "teacher"}),
        json.dumps({**data, "source": 123}),
        json.dumps({**data, "model": None}),
        json.dumps({**data, "subject": "a\nb"}),
        json.dumps({**data, "topic": "../science"}),
        json.dumps({**data, "source": "https://doi.org/"}),
        json.dumps({**data, "limitations": " "}),
        json.dumps({**data, "observation": "a" * 501}),
        '{"topic":"math",' + json.dumps(data)[1:],
        "[" * 2000,
        " " * 32769,
    ]:
        path.write_text(raw, encoding="utf-8")
        with pytest.raises(ValueError):
            Packet.read(path)


def test_spam_copied_sources_and_conflicts(pilot: tuple[Community, Clock]) -> None:
    lab, _ = pilot
    packet = replace(SAMPLE, source="doi:10.1/example")
    case = lab.submit("author", packet)
    with pytest.raises(ValueError, match="Duplicate"):
        lab.submit(
            "other",
            replace(
                packet,
                topic="music",
                kind="replication",
                source="HTTPS://DOI.ORG/10.1/EXAMPLE/",
                observation=packet.observation.upper(),
            ),
        )
    team = lab.assign(case)
    assert set(team.reviewers) == {"first", "second"}
    assert team.checker == "teacher"
    with pytest.raises(ValueError, match="already drawn"):
        lab.assign(case)
    for fake in ("bot", "mentor", "teacher", "author", "other"):
        with pytest.raises(ValueError):
            lab.review(case, fake, "supports", "Looks right", independent=True)
    with pytest.raises(ValueError):
        lab.review(case, "first", "supports", "Reason", independent=False)
    with pytest.raises(CoreError):
        lab.review(
            case,
            "first",
            "supports",
            "Reason",
            confidence=float("nan"),
            independent=True,
        )
    assert (
        lab.review(
            case, "first", "supports", "Reason", confidence=0.4, independent=True
        )
        == "pending"
    )
    for fake in ("first", "second"):
        with pytest.raises(ValueError):
            lab.review(
                case, fake, "supports", "REASON", confidence=0.4, independent=True
            )
    assert (
        lab.review(
            case, "second", "supports", "Verified", confidence=0.2, independent=True
        )
        == "procedurally_supported"
    )
    assert not lab.profile("author", TOPIC).pending
    with pytest.raises(ValueError):
        check(lab, case, team, source="https://doi.org/10.1/Example")
    with pytest.raises(ValueError):
        check(lab, case, replace(team, checker="mentor"))
    assert set(check(lab, case, team)) == {"author", "first", "second"}
    with pytest.raises(ValueError):
        check(lab, case, team, source="new")
    with CEG(lab.database, provenance_label="community-v1") as graph:
        assert graph.analyze(case).status == AnalysisStatus.UNVERIFIED
        assert graph.get_claim(case).evidence[0].source_label == packet.source


@pytest.mark.parametrize(
    ("verdicts", "status"),
    [
        (("supports", "rejects"), "contested"),
        (("abstain", "abstain"), "abstain"),
        (("supports", "abstain"), "contested"),
    ],
)
def test_uncertainty_does_not_issue_marks(
    pilot: tuple[Community, Clock], verdicts: tuple[str, str], status: str
) -> None:
    lab, _ = pilot
    case = lab.submit("author", SAMPLE)
    team = panel(lab, case, verdicts)
    assert lab.history(case)[-1].data["status"] == status
    assert check(lab, case, team) == ()
    assert [r.data["verdict"] for r in lab.history(case) if r.kind == "review"] == list(
        verdicts
    )


def test_reviewer_credit_requires_educator_attribution(
    pilot: tuple[Community, Clock],
) -> None:
    lab, clock = pilot
    case = lab.submit("author", SAMPLE)
    team = panel(lab, case)
    lab.check_value(
        case,
        team.checker,
        "independent workbook",
        "Only the first replication helped",
        useful=False,
        reviewers=("first",),
        independent=True,
    )
    clock.now += WEEK
    assert lab.profile("first", TOPIC).credits == 1
    for actor in ("author", "teacher", "second"):
        assert lab.profile(actor, TOPIC).credits == 0


def test_double_spend_and_reversal(pilot: tuple[Community, Clock]) -> None:
    lab, clock = pilot
    case = lab.submit("author", SAMPLE)
    check(lab, case, panel(lab, case))
    (mark,) = lab.profile("author", TOPIC).pending
    assert not lab.verify("author", TOPIC, mark)
    clock.now += WEEK - timedelta(seconds=1)
    with pytest.raises(ValueError):
        lab.unlock("author", TOPIC, "advanced")
    clock.now += timedelta(seconds=1)
    assert lab.verify("author", TOPIC, mark)
    assert not lab.verify("author", "music", mark)
    assert not lab.verify("mentor", TOPIC, mark)
    assert not lab.verify("author", TOPIC, replace(mark, action="discovery"))

    def request(resource: str) -> str:
        try:
            return lab.unlock("author", TOPIC, resource)
        except ValueError:
            return ""

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(request, ["advanced", "bonus"]))
    assert sum(bool(result) for result in results) == 1
    assert [request("advanced"), request("bonus")] == results
    assert lab.verify("author", TOPIC, mark)

    for actor in ("author", "mentor", "first", "teacher"):
        with pytest.raises(ValueError):
            lab.challenge(case, actor, "new", "problem", direction="weaken")
    lab.challenge(case, "other", "new", "problem", direction="weaken")
    assert not lab.verify("author", TOPIC, mark)
    assert lab.profile("author", TOPIC).deficit == 1
    assert lab.profile("first", TOPIC).credits == 0
    with pytest.raises(ValueError, match="independent"):
        lab.assign(case)
    for name in ("new-a", "new-b", "new-c"):
        lab.enroll(name, "educator", name, (TOPIC,))
    team = panel(lab, case, ("rejects", "rejects"))
    assert {*team.reviewers, team.checker} == {"new-a", "new-b", "new-c"}
    assert "other" in check(lab, case, team, source="Independent correction")
    clock.now += WEEK
    assert lab.profile("other", TOPIC).active[0].action == "challenge"
    assert not lab.verify("author", TOPIC, mark)
    history = lab.history(case)
    first, second = [e for e in history if e.kind == "outcome"]
    appeal = next(e for e in history if e.kind == "challenge")
    assert first.data["outcome"] == appeal.data["predecessor"]
    assert first.data["revision"] != second.data["revision"] == appeal.data["revision"]


@pytest.mark.parametrize(("seed", "distinct"), [(1, False), (0, True)])
def test_sponsored_ai_and_credentials(
    pilot: tuple[Community, Clock],
    monkeypatch: pytest.MonkeyPatch,
    seed: int,
    distinct: bool,
) -> None:
    lab, clock = pilot
    with pytest.raises(ValueError):
        lab.enroll("clone", "ai", "different", (), sponsor="author")
    with pytest.raises(ValueError):
        lab.enroll("clone", "ai", "home", (TOPIC,), sponsor="bot")
    with pytest.raises(ValueError):
        lab.submit("bot", SAMPLE)
    packet = replace(SAMPLE, model="Example model v2")
    with pytest.raises(ValueError):
        lab.submit("author", packet)
    case = lab.submit("bot", packet)
    check(lab, case, panel(lab, case))
    clock.now += WEEK
    assert lab.profile("bot", TOPIC).active[0].model == packet.model
    assert lab.profile("bot", TOPIC).credits == 0
    assert lab.profile("mentor", TOPIC).credits == 0
    with pytest.raises(ValueError):
        lab.unlock("bot", TOPIC, "lesson")
    assert lab.profile("bot", TOPIC).credential is None
    # Exercise both group draws reproducibly. Production uses SystemRandom.
    monkeypatch.setattr("ceg.community.pilot.SystemRandom", lambda: Random(seed))
    lab.enroll("fresh", "educator", "fresh", (TOPIC,))
    case2 = lab.submit("bot", replace(packet, source="second source"))
    team = panel(lab, case2)
    check(lab, case2, team, source="second check")
    clock.now += WEEK
    proof = lab.profile("bot", TOPIC).credential
    assert (team.checker == "fresh") == distinct
    if not distinct:
        assert proof is None
    else:
        assert proof and lab.verify_authority("bot", TOPIC, proof)
        assert not lab.verify_authority("bot", "music", proof)
        assert not lab.verify_authority("bot", TOPIC, replace(proof, model="forged"))
        future = Community(lab.database, clock=lambda: proof.expires)
        assert not future.verify_authority("bot", TOPIC, proof)
    lab.challenge(case, "other", "correction", "Missing step", direction="weaken")
    assert lab.profile("bot", TOPIC).credential is None
    if proof:
        assert not lab.verify_authority("bot", TOPIC, proof)


def test_group_caps_and_reciprocal_assignments(pilot: tuple[Community, Clock]) -> None:
    lab, clock = pilot
    for index, actor in enumerate(("author", "mentor", "author")):
        case = lab.submit(actor, replace(SAMPLE, source=f"test {index}"))
        check(lab, case, panel(lab, case), source=f"check {index}")
    with pytest.raises(ValueError, match="limit"):
        lab.submit("bot", replace(SAMPLE, source="extra", model="v1"))
    other = lab.submit("first", replace(SAMPLE, source="swap"))
    with pytest.raises(ValueError, match="independent"):
        lab.assign(other)
    clock.now += WEEK
    assert lab.profile("first", TOPIC).credits == 3
    lab.submit("author", replace(SAMPLE, source="extra"))
    clock.now -= WEEK
    with pytest.raises(ValueError, match="Clock"):
        lab.profile("author", TOPIC)


def test_change_outside_review_cannot_inherit_marks(
    pilot: tuple[Community, Clock],
) -> None:
    lab, clock = pilot
    case = lab.submit("author", SAMPLE)
    check(lab, case, panel(lab, case))
    clock.now += WEEK
    (mark,) = lab.profile("author", TOPIC).active
    with CEG(lab.database) as graph:
        graph.add_context(case, {"scope": "different"})
    assert not lab.verify("author", TOPIC, mark)
    with pytest.raises(ValueError, match="Stale"):
        lab.challenge(case, "other", "new source", "Changed", direction="weaken")
