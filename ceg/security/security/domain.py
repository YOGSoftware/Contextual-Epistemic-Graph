"""Immutable security threat, control, finding, incident, and decision records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from ._validation import (
    MAX_COLLECTION_ITEMS,
    require_namespaced_id,
    validate_text,
    validate_tuple,
    validate_utc,
)
from .object import SecurityObject

__all__ = [
    "Control",
    "ControlKind",
    "ControlState",
    "Finding",
    "FindingOutcome",
    "Incident",
    "IncidentStatus",
    "InventoryCoverage",
    "RevisionRef",
    "RiskAcceptance",
    "SecurityActivity",
    "Severity",
    "Threat",
    "ThreatClass",
]


class ThreatClass(Enum):
    INFRASTRUCTURE = "infrastructure"
    EPISTEMIC = "epistemic"
    ECONOMIC = "economic"
    AI = "ai"
    GOVERNANCE = "governance"


class Severity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ControlKind(Enum):
    PREVENT = "prevent"
    DETECT = "detect"
    RESPOND = "respond"
    RECOVER = "recover"


class ControlState(Enum):
    PLANNED = "planned"
    IMPLEMENTED = "implemented"
    VERIFIED = "verified"
    FAILED = "failed"
    RETIRED = "retired"


class InventoryCoverage(Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"


class FindingOutcome(Enum):
    CONTROL_EVIDENCED = "control_evidenced"
    CONTROL_DECLARED = "control_declared"
    GAP = "gap"
    UNKNOWN = "unknown"


class IncidentStatus(Enum):
    DETECTED = "detected"
    CONTAINED = "contained"
    RECOVERED = "recovered"
    CLOSED = "closed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RevisionRef:
    id: Id
    version: Version
    provenance: ProvenanceRef

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("RevisionRef.id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("RevisionRef.version must be a Version")
        if self.provenance is None:
            raise MissingProvenanceError("RevisionRef requires provenance")
        if not isinstance(self.provenance, ProvenanceRef):
            raise MalformedInputError("RevisionRef.provenance must be a ProvenanceRef")


def _revision_key(value: RevisionRef) -> tuple[str, int, int, int]:
    return (
        str(value.id),
        value.version.major,
        value.version.minor,
        value.version.patch,
    )


def _validate_revisions(
    values: object,
    *,
    owner: str,
) -> tuple[RevisionRef, ...]:
    checked = validate_tuple(values, owner=owner, item_type=RevisionRef)
    revisions = tuple(value for value in checked if isinstance(value, RevisionRef))
    keys = tuple(_revision_key(value) for value in revisions)
    if keys != tuple(sorted(keys)) or len(keys) != len(set(keys)):
        raise MalformedInputError(f"{owner} must be unique and canonically sorted")
    stable = tuple(value.id for value in revisions)
    if len(stable) != len(set(stable)):
        raise MalformedInputError(f"{owner} cannot contain multiple revisions per id")
    return revisions


@dataclass(frozen=True, kw_only=True)
class SecurityActivity(SecurityObject):
    method: str
    method_version: Version
    actor: RevisionRef

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="SecurityActivity.id",
            kind=IdKind.ACTIVITY,
            prefix="security:activity:",
        )
        validate_text(self.method, owner="SecurityActivity.method", limit=256)
        if not isinstance(self.method_version, Version):
            raise MalformedInputError(
                "SecurityActivity.method_version must be a Version"
            )
        if (
            not isinstance(self.actor, RevisionRef)
            or self.actor.id.kind is not IdKind.AGENT
        ):
            raise MalformedInputError(
                "SecurityActivity.actor must reference an AGENT revision"
            )
        if self.provenance == self.actor.provenance:
            raise MalformedInputError(
                "SecurityActivity provenance must differ from actor provenance"
            )


@dataclass(frozen=True, kw_only=True)
class Threat(SecurityObject):
    threat_class: ThreatClass
    title: str
    asset: RevisionRef
    trust_boundary: str
    attacker: str
    attack: str
    impact: str
    severity: Severity
    residual_risk: str

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="Threat.id",
            kind=IdKind.ENTITY,
            prefix="security:threat:",
        )
        if not isinstance(self.threat_class, ThreatClass):
            raise MalformedInputError("Threat.threat_class must be a ThreatClass")
        if not isinstance(self.asset, RevisionRef):
            raise MalformedInputError("Threat.asset must be a RevisionRef")
        if not isinstance(self.severity, Severity):
            raise MalformedInputError("Threat.severity must be a Severity")
        for owner, value, limit in (
            ("Threat.title", self.title, 512),
            ("Threat.trust_boundary", self.trust_boundary, 1_024),
            ("Threat.attacker", self.attacker, 1_024),
            ("Threat.attack", self.attack, 4_096),
            ("Threat.impact", self.impact, 4_096),
            ("Threat.residual_risk", self.residual_risk, 4_096),
        ):
            validate_text(value, owner=owner, limit=limit)


@dataclass(frozen=True, kw_only=True)
class Control(SecurityObject):
    title: str
    kind: ControlKind
    state: ControlState
    owner: RevisionRef
    threats: tuple[RevisionRef, ...]
    description: str
    evidence: tuple[RevisionRef, ...] = ()
    audit_requirements: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="Control.id",
            kind=IdKind.ENTITY,
            prefix="security:control:",
        )
        validate_text(self.title, owner="Control.title", limit=512)
        validate_text(self.description, owner="Control.description", limit=4_096)
        if not isinstance(self.kind, ControlKind):
            raise MalformedInputError("Control.kind must be a ControlKind")
        if not isinstance(self.state, ControlState):
            raise MalformedInputError("Control.state must be a ControlState")
        if (
            not isinstance(self.owner, RevisionRef)
            or self.owner.id.kind is not IdKind.AGENT
        ):
            raise MalformedInputError("Control.owner must reference an AGENT revision")
        threats = _validate_revisions(self.threats, owner="Control.threats")
        if not threats:
            raise MalformedInputError("Control.threats must not be empty")
        for threat in threats:
            require_namespaced_id(
                threat.id,
                owner="Control.threats[].id",
                kind=IdKind.ENTITY,
                prefix="security:threat:",
            )
        evidence = _validate_revisions(self.evidence, owner="Control.evidence")
        if self.state is ControlState.VERIFIED and not evidence:
            raise MalformedInputError("VERIFIED Control requires evidence")
        if not isinstance(self.audit_requirements, tuple) or not all(
            isinstance(value, str) for value in self.audit_requirements
        ):
            raise MalformedInputError(
                "Control.audit_requirements must be a tuple of strings"
            )
        if len(self.audit_requirements) > MAX_COLLECTION_ITEMS:
            raise ResourceLimitError("Control.audit_requirements exceeds item limit")
        for value in self.audit_requirements:
            validate_text(value, owner="Control.audit_requirement", limit=1_024)
        if self.audit_requirements != tuple(sorted(set(self.audit_requirements))):
            raise MalformedInputError(
                "Control.audit_requirements must be unique and sorted"
            )


@dataclass(frozen=True, kw_only=True)
class Finding(SecurityObject):
    threat: RevisionRef
    controls: tuple[RevisionRef, ...]
    outcome: FindingOutcome
    coverage: InventoryCoverage
    activity: SecurityActivity
    detail: str

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="Finding.id",
            kind=IdKind.RESULT,
            prefix="security:finding:",
        )
        if not isinstance(self.threat, RevisionRef):
            raise MalformedInputError("Finding.threat must be a RevisionRef")
        require_namespaced_id(
            self.threat.id,
            owner="Finding.threat.id",
            kind=IdKind.ENTITY,
            prefix="security:threat:",
        )
        controls = _validate_revisions(self.controls, owner="Finding.controls")
        for control in controls:
            require_namespaced_id(
                control.id,
                owner="Finding.controls[].id",
                kind=IdKind.ENTITY,
                prefix="security:control:",
            )
        if not isinstance(self.outcome, FindingOutcome):
            raise MalformedInputError("Finding.outcome must be a FindingOutcome")
        if not isinstance(self.coverage, InventoryCoverage):
            raise MalformedInputError("Finding.coverage must be an InventoryCoverage")
        if not isinstance(self.activity, SecurityActivity):
            raise MalformedInputError("Finding.activity must be a SecurityActivity")
        validate_text(self.detail, owner="Finding.detail", limit=4_096)
        if self.version != self.activity.version:
            raise MalformedInputError("Finding version must match activity version")
        if self.provenance in {
            self.threat.provenance,
            self.activity.provenance,
            *(value.provenance for value in controls),
        }:
            raise MalformedInputError(
                "Finding provenance must differ from every input provenance"
            )
        if self.outcome is FindingOutcome.UNKNOWN:
            if (
                self.coverage is not InventoryCoverage.INCOMPLETE
                or self.uncertainty is None
                or controls
            ):
                raise MalformedInputError(
                    "UNKNOWN Finding requires incomplete coverage and uncertainty"
                )
        elif self.outcome is FindingOutcome.GAP:
            if self.coverage is not InventoryCoverage.COMPLETE or controls:
                raise MalformedInputError(
                    "GAP Finding requires complete coverage and no active controls"
                )
        elif not controls:
            raise MalformedInputError("control-present Finding requires controls")
        elif (
            self.outcome is FindingOutcome.CONTROL_EVIDENCED
            and self.uncertainty is None
        ):
            raise MalformedInputError(
                "CONTROL_EVIDENCED Finding requires effectiveness uncertainty"
            )


@dataclass(frozen=True, kw_only=True)
class Incident(SecurityObject):
    status: IncidentStatus
    summary: str
    detected_at: datetime
    reporter: RevisionRef
    threats: tuple[RevisionRef, ...]
    findings: tuple[RevisionRef, ...]
    artifacts: tuple[RevisionRef, ...]
    activity: SecurityActivity

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="Incident.id",
            kind=IdKind.RESULT,
            prefix="security:incident:",
        )
        if not isinstance(self.status, IncidentStatus):
            raise MalformedInputError("Incident.status must be an IncidentStatus")
        validate_text(self.summary, owner="Incident.summary", limit=8_192)
        validate_utc(self.detected_at, owner="Incident.detected_at")
        if self.detected_at > self.timestamp:
            raise MalformedInputError("Incident.detected_at cannot follow record time")
        if (
            not isinstance(self.reporter, RevisionRef)
            or self.reporter.id.kind is not IdKind.AGENT
        ):
            raise MalformedInputError(
                "Incident.reporter must reference an AGENT revision"
            )
        threats = _validate_revisions(self.threats, owner="Incident.threats")
        findings = _validate_revisions(self.findings, owner="Incident.findings")
        _validate_revisions(self.artifacts, owner="Incident.artifacts")
        for threat in threats:
            require_namespaced_id(
                threat.id,
                owner="Incident.threats[].id",
                kind=IdKind.ENTITY,
                prefix="security:threat:",
            )
        for finding in findings:
            require_namespaced_id(
                finding.id,
                owner="Incident.findings[].id",
                kind=IdKind.RESULT,
                prefix="security:finding:",
            )
        if not threats and not findings:
            raise MalformedInputError("Incident requires a threat or finding")
        if not isinstance(self.activity, SecurityActivity):
            raise MalformedInputError("Incident.activity must be a SecurityActivity")
        if self.version != self.activity.version:
            raise MalformedInputError("Incident version must match activity version")
        if self.status is IncidentStatus.UNKNOWN and self.uncertainty is None:
            raise MalformedInputError("UNKNOWN Incident requires uncertainty")
        if self.provenance in {
            self.reporter.provenance,
            self.activity.provenance,
            *(value.provenance for value in threats),
            *(value.provenance for value in findings),
            *(value.provenance for value in self.artifacts),
        }:
            raise MalformedInputError(
                "Incident provenance must differ from every input provenance"
            )


@dataclass(frozen=True, kw_only=True)
class RiskAcceptance(SecurityObject):
    threat: RevisionRef
    finding: RevisionRef
    approver: RevisionRef
    rationale: str
    conditions: tuple[str, ...]
    expires_at: datetime
    activity: SecurityActivity

    def __post_init__(self) -> None:
        super().__post_init__()
        require_namespaced_id(
            self.id,
            owner="RiskAcceptance.id",
            kind=IdKind.DECISION,
            prefix="security:risk-acceptance:",
        )
        if not isinstance(self.threat, RevisionRef):
            raise MalformedInputError("RiskAcceptance.threat must be a RevisionRef")
        require_namespaced_id(
            self.threat.id,
            owner="RiskAcceptance.threat.id",
            kind=IdKind.ENTITY,
            prefix="security:threat:",
        )
        if not isinstance(self.finding, RevisionRef):
            raise MalformedInputError("RiskAcceptance.finding must be a RevisionRef")
        require_namespaced_id(
            self.finding.id,
            owner="RiskAcceptance.finding.id",
            kind=IdKind.RESULT,
            prefix="security:finding:",
        )
        if (
            not isinstance(self.approver, RevisionRef)
            or self.approver.id.kind is not IdKind.AGENT
        ):
            raise MalformedInputError(
                "RiskAcceptance.approver must reference an AGENT revision"
            )
        validate_text(self.rationale, owner="RiskAcceptance.rationale", limit=8_192)
        if not isinstance(self.conditions, tuple) or not self.conditions:
            raise MalformedInputError("RiskAcceptance.conditions must not be empty")
        if len(self.conditions) > MAX_COLLECTION_ITEMS:
            raise ResourceLimitError("RiskAcceptance.conditions exceeds item limit")
        for condition in self.conditions:
            validate_text(condition, owner="RiskAcceptance.condition", limit=2_048)
        if self.conditions != tuple(sorted(set(self.conditions))):
            raise MalformedInputError(
                "RiskAcceptance.conditions must be unique and sorted"
            )
        validate_utc(self.expires_at, owner="RiskAcceptance.expires_at")
        if self.expires_at <= self.timestamp:
            raise MalformedInputError("RiskAcceptance must expire after record time")
        if not isinstance(self.activity, SecurityActivity):
            raise MalformedInputError(
                "RiskAcceptance.activity must be a SecurityActivity"
            )
        if self.version != self.activity.version:
            raise MalformedInputError(
                "RiskAcceptance version must match activity version"
            )
        if self.provenance in {
            self.threat.provenance,
            self.finding.provenance,
            self.approver.provenance,
            self.activity.provenance,
        }:
            raise MalformedInputError(
                "RiskAcceptance provenance must differ from every input provenance"
            )
