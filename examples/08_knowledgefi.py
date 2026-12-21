"""An offline class, with a simulated clock and an intentionally mistaken panel."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from ceg.community import Community, Packet

TOPIC = "mathematics"


def assess(
    lab: Community,
    case: str,
    verdict: str,
    reasons: tuple[str, str],
    source: str,
    finding: str,
) -> None:
    team = lab.assign(case)
    for actor, rationale in zip(team.reviewers, reasons, strict=True):
        status = lab.review(
            case, actor, verdict, rationale, confidence=0.7, independent=True
        )
    print(f"Panel decision for {case} = {status}")
    lab.check_value(
        case,
        team.checker,
        source,
        finding,
        useful=True,
        reviewers=team.reviewers,
        independent=True,
    )


def main() -> None:
    sample = Packet.read(Path(__file__).parent / "data" / "odd_numbers.json")
    with TemporaryDirectory() as folder:
        now = datetime.now(timezone.utc)
        lab = Community(Path(folder) / "class.sqlite3", clock=lambda: now)
        lab.enroll("lee", "student", "east", ())
        lab.enroll("sam", "educator", "west", ())
        lab.enroll("agent", "ai", "west", (), sponsor="sam")
        for i in range(6):
            lab.enroll(f"reader-{i}", "educator", f"group-{i}", (TOPIC,))

        lesson = lab.submit("lee", sample)
        assess(
            lab,
            lesson,
            "supports",
            (
                "I counted the new row and column with their shared corner once.",
                "For each n, the difference between successive squares is 2n + 1.",
            ),
            "Class exercise A, pairing first and last terms",
            "Pairing terms gives mean n across n terms. The diagram helps explain why.",
        )
        print("Credits during hold", lab.profile("lee", TOPIC).credits)
        now += timedelta(days=7)
        (mark,) = lab.profile("lee", TOPIC).active
        print("Study receipt", lab.unlock("lee", TOPIC, "next-square"))
        print("Practice unlocked. How many dots take a 12 by 12 square to 13 by 13?")
        print("Subject record still valid after use", lab.verify("lee", TOPIC, mark))

        # Synthetic failure. Both reviewers and the checker miss a counterexample.
        mistaken = replace(
            sample,
            kind="discovery",
            model="ExampleBot v1",
            subject="Every odd integer greater than one",
            predicate="is",
            object="prime",
            context="Positive integers",
            source="Small trial A, integers 3, 5 and 7",
            observation="3, 5 and 7 are prime.",
            limitations="Only three cases checked.",
        )
        case = lab.submit("agent", mistaken)
        assess(
            lab,
            case,
            "supports",
            (
                "My trial division agreed for 3 and 5.",
                "Seven also has no proper divisor.",
            ),
            "Small trial B, integers 11 and 13",
            "Two more examples matched.",
        )
        now += timedelta(days=7)
        ai = lab.profile("agent", TOPIC)
        print("Mistaken AI recognition", len(ai.active), "AI study credits", ai.credits)
        lab.challenge(
            case,
            "lee",
            "Counterexample, 9 = 3 × 3",
            "Nine is odd and has a proper divisor.",
            direction="weaken",
        )
        print("Old AI record still valid", lab.verify("agent", TOPIC, ai.active[0]))
        assess(
            lab,
            case,
            "rejects",
            (
                "Nine is within scope and is divisible by three.",
                "One counterexample suffices for a universal statement.",
            ),
            "Independent factor check, 15 = 3 × 5",
            "A second example confirms the error.",
        )
        now += timedelta(days=7)
        print(
            "Lee's active contributions",
            [m.action for m in lab.profile("lee", TOPIC).active],
        )
        print("Both panel decisions remain in the history. No real assets were issued.")


if __name__ == "__main__":
    main()
