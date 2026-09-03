"""Conservative structural control assessment and sensitive workflows."""

from __future__ import annotations

import hashlib
from datetime import datetime

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from .auth import (
    AuthorizationPort,
    ReferenceResolver,
    SecurityAction,
    authorize,
    require_resolved,
)
from .domain import (
    Control,
    ControlState,
    Finding,
    FindingOutcome,
    Incident,
    IncidentStatus,
    InventoryCoverage,
    RevisionRef,
    RiskAcceptance,
    SecurityActivity,
    Threat,
)
from .uncertainty import Uncertainty

__all__ = ["accept_risk", "assess_controls", "record_incident"]

MAX_CONTROLS = 1_024


def revision(value: object) -> RevisionRef:
    identity = getattr(value, "id", None)
    version = getattr(value, "version", None)
    provenance = getattr(value, "provenance", None)
    if (
        not isinstance(identity, Id)
        or not isinstance(version, Version)
        or not isinstance(provenance, ProvenanceRef)
    ):
        raise MalformedInputError("value must expose id, version, and provenance")
    return RevisionRef(identity, version, provenance)


def _digest(*values: object) -> str:
    encoded = "\x1f".join(str(value) for value in values).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _validate_assessment_inputs(
    threat: Threat,
    controls: tuple[Control, ...],
    activity: SecurityActivity,
    coverage: InventoryCoverage,
) -> None:
    if not isinstance(threat, Threat):
        raise MalformedInputError("threat must be a Threat")
    if not isinstance(controls, tuple) or not all(
        isinstance(control, Control) for control in controls
    ):
        raise MalformedInputError("controls must be a tuple of Control")
    if len(controls) > MAX_CONTROLS:
        raise ResourceLimitError(f"controls exceeds {MAX_CONTROLS} items")
    if not isinstance(activity, SecurityActivity):
        raise MalformedInputError("activity must be a SecurityActivity")
    if not isinstance(coverage, InventoryCoverage):
        raise MalformedInputError("coverage must be an InventoryCoverage")
    exact = tuple((control.id, control.version) for control in controls)
    if len(exact) != len(set(exact)):
        raise AdversarialInputError("controls contain duplicate exact revisions")
    stable = tuple(control.id for control in controls)
    if len(stable) != len(set(stable)):
        raise AdversarialInputError("controls contain multiple revisions per identity")
    input_provenance = {
        threat.provenance,
        *(control.provenance for control in controls),
    }
    if activity.provenance in input_provenance:
        raise MalformedInputError(
            "assessment activity provenance must differ from input provenance"
        )


def assess_controls(
    threat: Threat,
    controls: tuple[Control, ...],
    activity: SecurityActivity,
    coverage: InventoryCoverage,
    *,
    provenance: ProvenanceRef,
    timestamp: datetime,
) -> Finding:
    """Classify documented coverage without claiming that a control is effective."""

    _validate_assessment_inputs(threat, controls, activity, coverage)
    target = revision(threat)
    matching = tuple(control for control in controls if target in control.threats)
    evidenced = tuple(
        control
        for control in matching
        if control.state is ControlState.VERIFIED and control.evidence
    )
    declared = tuple(
        control
        for control in matching
        if control.state
        in {ControlState.PLANNED, ControlState.IMPLEMENTED, ControlState.VERIFIED}
    )
    if evidenced:
        selected = declared
        outcome = FindingOutcome.CONTROL_EVIDENCED
        detail = "Exact control revisions have explicit verification evidence."
        uncertainty = Uncertainty(
            "Verification evidence presence does not prove control effectiveness."
        )
    elif declared:
        selected = declared
        outcome = FindingOutcome.CONTROL_DECLARED
        detail = "Exact control revisions are declared without verification evidence."
        uncertainty = Uncertainty(
            "Declared or implemented controls remain empirically unverified."
        )
    elif coverage is InventoryCoverage.COMPLETE:
        selected = ()
        outcome = FindingOutcome.GAP
        detail = "No active control targets the threat in the complete inventory."
        uncertainty = None
    else:
        selected = ()
        outcome = FindingOutcome.UNKNOWN
        detail = "Control coverage cannot be determined from an incomplete inventory."
        uncertainty = Uncertainty("The supplied control inventory is incomplete.")
    selected_refs = tuple(
        sorted(
            (revision(control) for control in selected),
            key=lambda value: str(value.id),
        )
    )
    identity = Id(
        IdKind.RESULT,
        "security:finding:"
        + _digest(
            threat.id,
            threat.version,
            activity.id,
            activity.version,
            coverage.value,
            *(f"{value.id}@{value.version}" for value in selected_refs),
        ),
    )
    return Finding(
        id=identity,
        version=activity.version,
        provenance=provenance,
        timestamp=timestamp,
        uncertainty=uncertainty,
        threat=target,
        controls=selected_refs,
        outcome=outcome,
        coverage=coverage,
        activity=activity,
        detail=detail,
    )


def record_incident(
    *,
    id: Id,
    version: Version,
    provenance: ProvenanceRef,
    timestamp: datetime,
    status: IncidentStatus,
    summary: str,
    detected_at: datetime,
    reporter: RevisionRef,
    threats: tuple[RevisionRef, ...],
    findings: tuple[RevisionRef, ...],
    artifacts: tuple[RevisionRef, ...],
    activity: SecurityActivity,
    uncertainty: Uncertainty | None,
    authority: AuthorizationPort,
    resolver: ReferenceResolver,
) -> Incident:
    authorize(authority, reporter, SecurityAction.RECORD_INCIDENT, id)
    require_resolved(
        resolver,
        (reporter, *threats, *findings, *artifacts, activity.actor),
    )
    return Incident(
        id=id,
        version=version,
        provenance=provenance,
        timestamp=timestamp,
        uncertainty=uncertainty,
        status=status,
        summary=summary,
        detected_at=detected_at,
        reporter=reporter,
        threats=threats,
        findings=findings,
        artifacts=artifacts,
        activity=activity,
    )


def accept_risk(
    threat: Threat,
    finding: Finding,
    *,
    id: Id,
    version: Version,
    provenance: ProvenanceRef,
    timestamp: datetime,
    approver: RevisionRef,
    rationale: str,
    conditions: tuple[str, ...],
    expires_at: datetime,
    activity: SecurityActivity,
    uncertainty: Uncertainty | None,
    authority: AuthorizationPort,
    resolver: ReferenceResolver,
) -> RiskAcceptance:
    if not isinstance(threat, Threat) or not isinstance(finding, Finding):
        raise MalformedInputError("accept_risk requires Threat and Finding")
    threat_ref = revision(threat)
    finding_ref = revision(finding)
    if finding.threat != threat_ref:
        raise MalformedInputError("finding must assess the exact accepted threat")
    authorize(authority, approver, SecurityAction.ACCEPT_RISK, threat.id)
    require_resolved(
        resolver,
        (approver, threat_ref, finding_ref, activity.actor),
    )
    return RiskAcceptance(
        id=id,
        version=version,
        provenance=provenance,
        timestamp=timestamp,
        uncertainty=uncertainty,
        threat=threat_ref,
        finding=finding_ref,
        approver=approver,
        rationale=rationale,
        conditions=conditions,
        expires_at=expires_at,
        activity=activity,
    )
