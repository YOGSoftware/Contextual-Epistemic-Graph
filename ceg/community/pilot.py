"""Steward commands for a trusted local classroom, never a public network API."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import SystemRandom

from validation import OutcomeStatus

from ceg import CEG

from .ledger import (
    WEEKLY_CAP,
    Assignment,
    Entry,
    Ledger,
    Mark,
    Profile,
    SubjectCredential,
)
from .packet import Packet, normalize, origin, slug, text
from .panel import Ballot, evaluate


def _utc() -> datetime:
    return datetime.now(timezone.utc)


def _attest(independent: bool) -> None:
    if independent is not True:
        raise ValueError("Independent review and conflict disclosure are required")


def _model(person: Entry, model: str) -> None:
    if person.data["role"] == "ai":
        text(model)
    elif model != "":
        raise ValueError("Attribute machine proposals to a sponsored AI account")


def _panel(db: Ledger, rows: list[Entry], topic: str) -> Assignment:
    # Draw groups first so registering more names does not buy more tickets.
    excluded = {
        db.group(row.actor) for row in rows if row.kind in ("submit", "challenge")
    }
    for row in rows:
        if row.kind == "assign":
            excluded.update(
                db.group(a) for a in (*row.data["reviewers"], row.data["checker"])
            )

    # Block direct review swaps, including accounts under the same operator.
    authors = {e.case: db.group(e.actor) for e in db.log if e.kind == "submit"}
    for row in db.log:
        if row.kind == "assign" and any(
            db.group(a) == authors[rows[0].case]
            for a in (*row.data["reviewers"], row.data["checker"])
        ):
            excluded.add(authors[row.case])

    pool: dict[str, list[str]] = defaultdict(list)
    educators: dict[str, list[str]] = defaultdict(list)
    for name, person in db.members.items():
        group = db.group(name)
        if (
            group in excluded
            or topic not in person.data["topics"]
            or person.data["role"] == "ai"
        ):
            continue
        pool[group].append(name)
        if person.data["role"] == "educator":
            educators[group].append(name)
    if len(pool) < 3 or not educators:
        raise ValueError("Need three independent subject groups including an educator")
    rng = SystemRandom()
    group = rng.choice(list(educators))
    checker = rng.choice(educators[group])
    del pool[group]
    first, second = rng.sample(list(pool), 2)
    return Assignment((rng.choice(pool[first]), rng.choice(pool[second])), checker)


class Community:
    """Open a local pilot. Only the trusted operator can call these commands.

    Actor names are references to externally checked identities. Neither this
    class nor a JSON packet authenticates an actor. Clock injection is for tests.
    """

    def __init__(self, database: str | Path, *, clock: Callable[[], datetime] = _utc):
        if not str(database) or str(database) == ":memory:":
            raise ValueError("Use a durable classroom database path")
        self.database = database
        self.clock = clock

    @contextmanager
    def _session(self) -> Iterator[Ledger]:
        with CEG.atomic(self.database, provenance_label="community-v1") as (
            graph,
            store,
        ):
            now = self.clock()
            if now.utcoffset() != timedelta(0):
                raise ValueError("Expected a UTC clock")
            yield Ledger(graph, store, now)

    def enroll(
        self,
        actor: str,
        role: str,
        group: str,
        topics: tuple[str, ...],
        *,
        sponsor: str = "",
    ) -> None:
        """Record a screened affiliation. Topics authorize review, never authorship."""
        slug(actor)
        slug(group)
        if role not in ("student", "educator", "ai") or actor == "steward":
            raise ValueError("Invalid participant or role")
        if (
            not isinstance(topics, tuple)
            or len(topics) > 50
            or len(set(map(slug, topics))) != len(topics)
        ):
            raise ValueError("Specify up to 50 distinct review topics")
        with self._session() as db:
            if actor in db.members:
                raise ValueError("Participant already enrolled")
            if role == "ai":
                if (
                    topics
                    or db.member(sponsor).data["role"] == "ai"
                    or db.group(sponsor) != group
                ):
                    raise ValueError(
                        "AI requires a human sponsor in the same group and no review topics"
                    )
            elif sponsor:
                raise ValueError("Only AI participants require sponsors")
            db.append(
                "enroll", actor, role=role, group=group, topics=topics, sponsor=sponsor
            )

    def submit(self, actor: str, packet: Packet) -> str:
        """Pin an attributed, contextual proposal and observation as CEG revisions."""
        with self._session() as db:
            _model(db.member(actor), packet.model)
            case = packet.case
            if any(row.case == case for row in db.log):
                raise ValueError(
                    "Duplicate observation. Challenge the existing case instead."
                )
            if (
                sum(
                    e.kind == "submit"
                    and db.group(e.actor) == db.group(actor)
                    and e.at.isocalendar()[:2] == db.now.isocalendar()[:2]
                    for e in db.log
                )
                >= WEEKLY_CAP
            ):
                raise ValueError("Weekly group submission limit reached")
            claim = db.graph.submit_claim(
                subject=packet.subject,
                predicate=packet.predicate,
                object=packet.object,
                claim_id=case,
                provenance_note=f"{packet.kind} by {actor}",
            )
            claim = db.graph.add_context(
                claim,
                {"topic": packet.topic, "scope": packet.context},
                definitions={
                    "topic": "Review subject",
                    "scope": "Conditions in which the claim applies",
                },
            )
            db.graph.add_evidence(
                claim,
                source=packet.source,
                observation=packet.observation,
                direction=packet.direction,
            )
            db.append(
                "submit",
                actor,
                case,
                revision=str(db.graph.get_claim(case).ref),
                packet=asdict(packet),
            )
            return case

    def assign(self, case: str) -> Assignment:
        with self._session() as db:
            if db.current(case)[-1].kind not in ("submit", "challenge"):
                raise ValueError("Panel already drawn")
            rows = db.history(case)
            panel = _panel(db, rows, rows[0].data["packet"]["topic"])
            db.append("assign", "steward", case, **asdict(panel))
            return panel

    def review(
        self,
        case: str,
        actor: str,
        verdict: str,
        rationale: str,
        *,
        confidence: float | None = None,
        independent: bool,
    ) -> str:
        """The second review produces a procedural decision, never a reward."""
        _attest(independent)
        with self._session() as db:
            rows = db.current(case)
            if (
                rows[-1].kind not in ("assign", "review")
                or actor not in rows[1].data["reviewers"]
            ):
                raise ValueError(
                    "Only assigned reviewers can vote once on an open panel"
                )
            if any(r.actor == actor for r in rows[2:]):
                raise ValueError("Already reviewed")
            vote = Ballot(actor, verdict, text(rationale), db.now, confidence)
            if any(
                normalize(r.data["rationale"]) == normalize(rationale) for r in rows[2:]
            ):
                raise ValueError("Copied review rationale")
            db.append(
                "review",
                actor,
                case,
                verdict=verdict,
                rationale=rationale,
                confidence=confidence,
                independent=True,
            )
            if len(rows) == 2:
                return "pending"
            previous = rows[2]
            first = Ballot(
                previous.actor,
                previous.data["verdict"],
                previous.data["rationale"],
                previous.at,
                previous.data["confidence"],
            )
            revisions = db.graph.claim_history(case)
            lineage = tuple(
                anchor
                for revision in revisions
                for anchor in db.graph.provenance_of(revision).anchors
            )
            author = db.history(case)[0].actor
            result = evaluate(revisions[-1], lineage, author, (first, vote))
            db.append(
                "outcome",
                "steward",
                case,
                revision=str(revisions[-1].ref),
                outcome=f"{result.id}@{result.version}",
                status=result.status.value,
                flags=[flag.value for flag in result.submission.flags],
            )
            return result.status.value

    def check_value(
        self,
        case: str,
        actor: str,
        source: str,
        reason: str,
        *,
        useful: bool,
        reviewers: tuple[str, ...],
        independent: bool,
    ) -> tuple[str, ...]:
        """Record an educator's independent check and cap trial recognition."""
        _attest(independent)
        if not isinstance(useful, bool) or not isinstance(reviewers, tuple):
            raise TypeError(
                "Specify usefulness and an explicit tuple of useful reviewers"
            )
        with self._session() as db:
            rows = db.current(case)
            result = rows[-1]
            if result.kind != "outcome" or actor != rows[1].data["checker"]:
                raise ValueError(
                    "Only the assigned educator may check a completed panel once"
                )
            if len(set(reviewers)) != len(reviewers) or not set(reviewers) <= set(
                rows[1].data["reviewers"]
            ):
                raise ValueError("Name only distinct members of this panel")
            history = db.history(case)
            original = history[0]
            packet = original.data["packet"]
            origins = {
                origin(b.source_label) for b in db.graph.get_claim(case).evidence
            }
            if origin(source) in origins or any(
                e.kind == "check" and origin(e.data["source"]) == origin(source)
                for e in db.log
            ):
                raise ValueError("Supply a distinct, unused independent check source")
            status = OutcomeStatus(result.data["status"])
            proposals: dict[str, str] = {}
            models = {}
            if status in (
                OutcomeStatus.PROCEDURALLY_SUPPORTED,
                OutcomeStatus.PROCEDURALLY_REJECTED,
            ):
                if useful and status is OutcomeStatus.PROCEDURALLY_SUPPORTED:
                    proposals[original.actor] = packet["kind"]
                    models[original.actor] = packet["model"]
                elif (
                    useful
                    and rows[0].kind == "challenge"
                    and rows[0].data["prior_supported"]
                ):
                    proposals[rows[0].actor] = "challenge"
                    models[rows[0].actor] = rows[0].data["model"]
                proposals.update(dict.fromkeys(reviewers, "review"))
            awards = db.limit(proposals)
            db.append(
                "check",
                actor,
                case,
                source=source,
                reason=text(reason),
                useful=useful,
                reviewers=reviewers,
                independent=True,
                awards=awards,
                models=models,
                contribution_source=packet["source"]
                if status is OutcomeStatus.PROCEDURALLY_SUPPORTED
                else rows[0].data.get("source", packet["source"]),
                topic=packet["topic"],
                revision=result.data["revision"],
                outcome=result.data["outcome"],
            )
            return tuple(awards)

    def challenge(
        self,
        case: str,
        actor: str,
        source: str,
        reason: str,
        *,
        direction: str,
        model: str = "",
    ) -> None:
        """Append evidence and retire old recognition immediately, even if short of reviewers."""
        with self._session() as db:
            _model(db.member(actor), model)
            rows = db.current(case)
            if rows[-1].kind not in ("outcome", "check"):
                raise ValueError("A challenge requires a completed panel")
            outcome = next(r for r in rows if r.kind == "outcome")
            history = db.history(case)
            involved = {
                db.group(row.actor)
                for row in history
                if row.kind in ("submit", "challenge", "review", "check")
            }
            involved.update(
                db.group(row.data["checker"]) for row in history if row.kind == "assign"
            )
            if db.group(actor) in involved:
                raise ValueError("Independent challenger required")
            if direction not in ("support", "weaken", "neutral"):
                raise ValueError("Missing evidence direction")
            claim = db.graph.get_claim(case)
            if any(
                origin(b.source_label) == origin(source) for b in claim.evidence
            ) or any(
                e.kind == "check" and origin(e.data["source"]) == origin(source)
                for e in history
            ):
                raise ValueError("A challenge must provide a new source")
            db.graph.add_evidence(
                claim,
                source=source,
                observation=text(reason),
                direction=direction,
                provenance_note=f"challenge by {actor}",
            )
            db.append(
                "challenge",
                actor,
                case,
                source=source,
                reason=reason,
                direction=direction,
                model=model,
                revision=str(db.graph.get_claim(case).ref),
                predecessor=outcome.data["outcome"],
                prior_supported=outcome.data["status"]
                == OutcomeStatus.PROCEDURALLY_SUPPORTED.value,
            )

    def history(self, case: str) -> tuple[Entry, ...]:
        with self._session() as db:
            return tuple(db.history(case))

    def profile(self, actor: str, topic: str) -> Profile:
        """Fresh, subject-specific participation evidence and human study balance."""
        with self._session() as db:
            return db.profile(actor, topic)

    def verify(self, actor: str, topic: str, mark: Mark) -> bool:
        """Verify exact live attribution against this issuer. A copy is not a credential."""
        return mark in self.profile(actor, topic).active

    def verify_authority(
        self, actor: str, topic: str, proof: SubjectCredential
    ) -> bool:
        """Match the current local subject credential, including its two receipts."""
        return (
            isinstance(proof, SubjectCredential)
            and self.profile(actor, topic).credential == proof
        )

    def unlock(self, actor: str, topic: str, resource: str) -> str:
        """Grant one fixed-cost mock resource per person and topic, retry safely."""
        slug(resource)
        with self._session() as db:
            if db.member(actor).data["role"] == "ai":
                raise ValueError("Only humans can unlock study resources")
            profile = db.profile(actor, topic)
            for row in db.log:
                if (
                    row.kind == "unlock"
                    and row.actor == actor
                    and row.data["topic"] == topic
                    and row.data["resource"] == resource
                ):
                    return f"access-{row.number}"
            if profile.credits < 1:
                raise ValueError("No mature study credit in this subject")
            receipt = db.append("unlock", actor, topic=topic, resource=resource)
            return f"access-{receipt.number}"
