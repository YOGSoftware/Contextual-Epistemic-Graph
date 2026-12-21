"""Check a public contribution or operate a trusted local community ledger."""

from __future__ import annotations

import argparse
import json
import sqlite3
from dataclasses import asdict

from core import CoreError

from .packet import Packet


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m ceg.community", description=__doc__, allow_abbrev=False
    )
    parser.add_argument("--db", help="steward database path, required except for check")
    actions = parser.add_subparsers(dest="action", required=True)

    def command(name: str, help: str, *fields: str) -> argparse.ArgumentParser:
        cmd = actions.add_parser(name, help=help, allow_abbrev=False)
        for field in fields:
            cmd.add_argument(field)
        return cmd

    command("check", "check packet format offline without opening a database", "path")
    enroll = command("enroll", "register a verified participant", "actor")
    enroll.add_argument("role", choices=("student", "educator", "ai"))
    enroll.add_argument("group", help="conflict group")
    enroll.add_argument("topics", nargs="*", help="verified reviewer qualifications")
    enroll.add_argument("--sponsor", default="", help="human sponsor for AI")
    command("submit", "record a contribution", "actor", "path")
    command("assign", "select a review panel", "case")
    review = command("review", "record a panel review", "case", "actor")
    review.add_argument("verdict", choices=("supports", "rejects", "abstain"))
    review.add_argument("rationale")
    review.add_argument(
        "--confidence", type=float, help="0 to 1, optional for abstention"
    )
    evidence = ("case", "actor", "source", "reason")
    value = command("check-value", "record an independent usefulness check", *evidence)
    value.add_argument("--useful", action=argparse.BooleanOptionalAction, required=True)
    value.add_argument(
        "--reviewer", action="append", default=[], help="repeat per reviewer"
    )
    for cmd in (review, value):
        cmd.add_argument(
            "--independent",
            action="store_true",
            required=True,
            help="attest that this assessment is free of conflicts",
        )
    challenge = command("challenge", "request review of new evidence", *evidence)
    challenge.add_argument(
        "--direction", choices=("support", "weaken", "neutral"), required=True
    )
    challenge.add_argument("--model", default="")
    command("history", "inspect a case", "case")
    command("profile", "inspect subject-specific standing", "actor", "topic")
    command("unlock", "record a local resource unlock", "actor", "topic", "resource")
    return parser


def _run(args: argparse.Namespace) -> object:
    if args.action == "check":
        packet = Packet.read(args.path)
        return {"accepted": True, "case": packet.case, "scope": "format only"}
    if not args.db or not args.db.strip():
        raise ValueError("Provide --db PATH before the steward command")

    from . import Community

    community = Community(args.db)
    match args.action:
        case "enroll":
            community.enroll(
                args.actor,
                args.role,
                args.group,
                tuple(args.topics),
                sponsor=args.sponsor,
            )
            return {"enrolled": args.actor}
        case "submit":
            return {"case": community.submit(args.actor, Packet.read(args.path))}
        case "assign":
            return asdict(community.assign(args.case))
        case "review":
            status = community.review(
                args.case,
                args.actor,
                args.verdict,
                args.rationale,
                confidence=args.confidence,
                independent=args.independent,
            )
            return {"status": status}
        case "check-value":
            awards = community.check_value(
                args.case,
                args.actor,
                args.source,
                args.reason,
                useful=args.useful,
                reviewers=tuple(args.reviewer),
                independent=args.independent,
            )
            return {"awards": awards}
        case "challenge":
            community.challenge(
                args.case,
                args.actor,
                args.source,
                args.reason,
                direction=args.direction,
                model=args.model,
            )
            return {"challenged": args.case}
        case "history":
            return [asdict(event) for event in community.history(args.case)]
        case "profile":
            return asdict(community.profile(args.actor, args.topic))
        case "unlock":
            return {"unlock": community.unlock(args.actor, args.topic, args.resource)}
    raise ValueError("Unknown command")


def main(argv: list[str] | None = None) -> None:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        print(json.dumps(_run(args), default=str, indent=2))
    except (ValueError, OSError, CoreError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
