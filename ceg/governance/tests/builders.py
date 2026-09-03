from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from core import Id, IdKind, ProvenanceRef, Version
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor

from governance import (
    GovernanceAction,
    GovernanceActivity,
    PolicyVersion,
    Proposal,
    ProposalKind,
    publish_policy,
    submit_proposal,
)

NOW = datetime(2026, 9, 3, tzinfo=timezone.utc)
V1 = Version(1)


@dataclass
class Lineage:
    store: InMemoryLineageStore
    counter: int = 0

    @classmethod
    def create(cls) -> Lineage:
        return cls(InMemoryLineageStore())

    def ref(self, label: str) -> ProvenanceRef:
        key = Id(IdKind.PROVENANCE, label)
        if self.store.latest_anchor(key) is None:
            self.store.append_anchor(
                ProvenanceAnchor(id=key, version=V1, label=label, timestamp=NOW)
            )
        return ProvenanceRef(key)

    def next_ref(self, label: str) -> ProvenanceRef:
        self.counter += 1
        return self.ref(f"{label}:{self.counter}")


class Authority:
    def __init__(self, *, allow: bool = True, malformed: bool = False) -> None:
        self.allow = allow
        self.malformed = malformed

    def allows(self, actor: AgentRef, action: object, subject: Id) -> bool:
        del actor, action, subject
        return "yes" if self.malformed else self.allow  # type: ignore[return-value]


def agent(lineage: Lineage, value: str, *, version: Version = V1) -> AgentRef:
    key = Id(IdKind.AGENT, value)
    existing = lineage.store.agent(key, version)
    if existing is not None:
        return existing
    record = AgentRef(
        id=key,
        agent=key,
        version=version,
        provenance=lineage.next_ref(f"agent:{value}:{version}"),
        timestamp=NOW,
        label=value,
    )
    lineage.store.append_agent(record)
    return record


def activity(
    lineage: Lineage,
    action: GovernanceAction,
    actor: AgentRef,
    value: str,
    *,
    version: Version = V1,
) -> GovernanceActivity:
    return GovernanceActivity(
        id=Id(IdKind.ACTIVITY, f"governance:{action.value}:{value}"),
        version=version,
        provenance=lineage.next_ref(f"governance-activity:{action.value}:{value}"),
        timestamp=NOW,
        action=action,
        method=f"ceg.governance.{action.value}-v{version.major}",
        actor=actor,
    )


def policy(lineage: Lineage, coordinator: AgentRef) -> PolicyVersion:
    return publish_policy(
        100,
        86_400,
        activity(
            lineage,
            GovernanceAction.PUBLISH_POLICY,
            coordinator,
            "policy",
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def protocol_proposal(
    lineage: Lineage,
    coordinator: AgentRef,
    current_policy: PolicyVersion | None = None,
    *,
    value: str = "protocol",
) -> Proposal:
    return submit_proposal(
        ProposalKind.PROTOCOL,
        Id(IdKind.RESULT, f"target:{value}"),
        V1,
        "Bounded protocol proposal",
        "Record a proposed protocol change without automatic adoption",
        current_policy or policy(lineage, coordinator),
        activity(
            lineage,
            GovernanceAction.SUBMIT_PROPOSAL,
            coordinator,
            value,
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
