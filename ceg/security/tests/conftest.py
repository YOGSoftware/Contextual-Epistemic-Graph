from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pytest
from core import Id, IdKind, ProvenanceRef, Version

from security import (
    Control,
    ControlKind,
    ControlState,
    RevisionRef,
    SecurityActivity,
    Severity,
    Threat,
    ThreatClass,
)

NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)
V2 = Version(2)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def ref(
    value: str,
    *,
    kind: IdKind = IdKind.ENTITY,
    version: Version = V1,
    source: str | None = None,
) -> RevisionRef:
    return RevisionRef(
        Id(kind, value), version, provenance(source or f"{value}:source")
    )


@dataclass
class Authority:
    allowed: bool = True

    def allows(self, actor: RevisionRef, action: object, subject: Id) -> bool:
        del actor, action, subject
        return self.allowed


@dataclass
class Resolver:
    allowed: frozenset[RevisionRef]

    def resolves(self, reference: RevisionRef) -> bool:
        return reference in self.allowed


@pytest.fixture
def actor() -> RevisionRef:
    return ref("agent:security-reviewer", kind=IdKind.AGENT)


@pytest.fixture
def activity(actor: RevisionRef) -> SecurityActivity:
    return SecurityActivity(
        id=Id(IdKind.ACTIVITY, "security:activity:baseline-v1"),
        version=V1,
        provenance=provenance("security:activity:run-source"),
        timestamp=NOW,
        method="structural-control-inventory",
        method_version=V1,
        actor=actor,
    )


@pytest.fixture
def threat() -> Threat:
    return Threat(
        id=Id(IdKind.ENTITY, "security:threat:prompt-injection"),
        version=V1,
        provenance=provenance("security:threat:source"),
        timestamp=NOW,
        threat_class=ThreatClass.AI,
        title="Untrusted instructions alter an AI proposal",
        asset=ref("ai:proposal:42", kind=IdKind.RESULT),
        trust_boundary="Untrusted retrieved text entering proposal generation",
        attacker="A contributor controlling retrieved text",
        attack="Embed instructions that redirect the proposal generator",
        impact="Unsupported claims or unsafe actions are proposed",
        severity=Severity.HIGH,
        residual_risk="Novel instruction encodings may evade structural isolation",
    )


def make_control(
    threat: Threat,
    *,
    state: ControlState = ControlState.IMPLEMENTED,
    evidence: tuple[RevisionRef, ...] = (),
    version: Version = V1,
    suffix: str = "isolation",
) -> Control:
    return Control(
        id=Id(IdKind.ENTITY, f"security:control:{suffix}"),
        version=version,
        provenance=provenance(f"security:control:{suffix}:source"),
        timestamp=NOW,
        title="Separate instructions from retrieved content",
        kind=ControlKind.PREVENT,
        state=state,
        owner=ref("agent:control-owner", kind=IdKind.AGENT),
        threats=(RevisionRef(threat.id, threat.version, threat.provenance),),
        description="Treat retrieved artifacts as data and preserve their source.",
        evidence=evidence,
        audit_requirements=("Record the exact artifact revision",),
    )


@pytest.fixture
def control(threat: Threat) -> Control:
    return make_control(threat)
