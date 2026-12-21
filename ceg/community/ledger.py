"""Transactional event journal and read-only classroom projections."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from core import Id, IdKind, Version
from storage import Event, SQLiteRepositoryAdapter

from ceg import CEG

from .packet import origin, slug

HOLD = timedelta(days=7)
WEEKLY_CAP = 3
WINDOW = timedelta(days=180)
_PREFIX = "community-v1-"


@dataclass(frozen=True)
class Entry:
    number: int
    at: datetime
    kind: str
    actor: str
    case: str
    data: dict[str, Any]


@dataclass(frozen=True)
class Assignment:
    reviewers: tuple[str, str]
    checker: str


@dataclass(frozen=True)
class Mark:
    """A subject-specific reference, verifiable against a trusted live journal."""

    actor: str
    topic: str
    role: str
    action: str
    case: str
    revision: str
    outcome: str
    checked_by: str
    receipt: int
    available: datetime
    model: str
    source: str


@dataclass(frozen=True)
class SubjectCredential:
    """Two independently checked contributions from the current observation window."""

    actor: str
    topic: str
    model: str
    receipts: tuple[int, int]
    expires: datetime


@dataclass(frozen=True)
class Profile:
    actor: str
    topic: str
    active: tuple[Mark, ...]
    pending: tuple[Mark, ...]
    spent: int
    credits: int
    deficit: int
    credential: SubjectCredential | None


class Ledger:
    """One command, one isolated workbench snapshot. All data is steward-local."""

    def __init__(self, graph: CEG, store: SQLiteRepositoryAdapter, now: datetime):
        self.graph = graph
        self.store = store
        self.now = now
        self.log: list[Entry] = []
        self.members: dict[str, Entry] = {}
        for event in store.events():
            if not event.id.value.startswith(_PREFIX):
                continue
            if event.id != self._next_id() or not isinstance(event.payload, str):
                raise ValueError("Incomplete community journal")
            row = Entry(
                len(self.log) + 1,
                event.timestamp,
                event.kind,
                **json.loads(event.payload),
            )
            self.log.append(row)
            if row.kind == "enroll":
                self.members[row.actor] = row
        if self.log and self.log[-1].at > now:
            raise ValueError("Clock is earlier than the last event")

    def _next_id(self) -> Id:
        return Id(IdKind.EVENT, f"{_PREFIX}{len(self.log) + 1:012d}")

    def append(self, kind: str, actor: str, case: str = "", **data: Any) -> Entry:
        payload = json.dumps(
            {"actor": actor, "case": case, "data": data},
            allow_nan=False,
            sort_keys=True,
        )
        self.store.append_event(
            Event(
                id=self._next_id(),
                version=Version(1),
                timestamp=self.now,
                provenance=self.graph.record_activity(
                    f"{kind} by {actor} {case}".strip()
                ),
                kind=kind,
                payload=payload,
            )
        )
        row = Entry(len(self.log) + 1, self.now, kind, actor, case, data)
        self.log.append(row)
        return row

    def member(self, actor: str) -> Entry:
        if slug(actor) not in self.members:
            raise ValueError("Unknown participant")
        return self.members[actor]

    def group(self, actor: str) -> str:
        return str(self.member(actor).data["group"])

    def history(self, case: str) -> list[Entry]:
        rows = [e for e in self.log if e.case == slug(case)]
        if not rows:
            raise ValueError("Unknown case")
        return rows

    def current(self, case: str) -> list[Entry]:
        rows = self.history(case)
        start = max(i for i, e in enumerate(rows) if e.kind in ("submit", "challenge"))
        if rows[start].data["revision"] != str(self.graph.get_claim(case).ref):
            raise ValueError("Stale case revision. Inspect the external change.")
        return rows[start:]

    def limit(self, proposals: dict[str, str]) -> dict[str, str]:
        # Consume the group allowance even when a later appeal voids a grant.
        week = self.now.isocalendar()[:2]
        used = Counter(
            self.group(actor)
            for e in self.log
            if e.kind == "check" and e.at.isocalendar()[:2] == week
            for actor in e.data["awards"]
        )
        allowed = {}
        for actor, action in proposals.items():
            group = self.group(actor)
            if used[group] < WEEKLY_CAP:
                allowed[actor] = action
                used[group] += 1
        return allowed

    def _credential(self, marks: list[Mark]) -> SubjectCredential | None:
        recent = [
            m
            for m in reversed(marks)
            if m.action != "review" and m.available + WINDOW > self.now
        ]
        for i, newer in enumerate(recent):
            for older in recent[i + 1 :]:
                if (
                    newer.model == older.model
                    and self.group(newer.checked_by) != self.group(older.checked_by)
                    and origin(newer.source) != origin(older.source)
                ):
                    return SubjectCredential(
                        newer.actor,
                        newer.topic,
                        newer.model,
                        (older.receipt, newer.receipt),
                        older.available + WINDOW,
                    )
        return None

    def profile(self, actor: str, topic: str) -> Profile:
        role = self.member(actor).data["role"]
        slug(topic)
        active: list[Mark] = []
        pending: list[Mark] = []
        spent = 0
        # Only the most recent round of each case remains eligible. Retiring
        # the old round takes effect immediately, even with no replacement panel.
        final = {e.case: e for e in self.log if e.case}
        for row in self.log:
            if (
                row.kind == "unlock"
                and row.actor == actor
                and row.data["topic"] == topic
            ):
                spent += 1
            if (
                row.kind != "check"
                or row.data["topic"] != topic
                or final[row.case] != row
            ):
                continue
            action = row.data["awards"].get(actor)
            if not action or row.data["revision"] != str(
                self.graph.get_claim(row.case).ref
            ):
                continue
            mark = Mark(
                actor,
                topic,
                role,
                action,
                row.case,
                row.data["revision"],
                row.data["outcome"],
                row.actor,
                row.number,
                row.at + HOLD,
                row.data["models"].get(actor, ""),
                row.data["source"]
                if action == "review"
                else row.data["contribution_source"],
            )
            (pending if self.now < mark.available else active).append(mark)
        balance = (0 if role == "ai" else len(active)) - spent
        return Profile(
            actor,
            topic,
            tuple(active),
            tuple(pending),
            spent,
            max(0, balance),
            max(0, -balance),
            self._credential(active),
        )
