from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest
from core import Id, IdKind, MalformedInputError, MissingProvenanceError

from security import (
    AuthorizationError,
    Control,
    Finding,
    IncidentStatus,
    InventoryCoverage,
    RevisionRef,
    SecurityActivity,
    Threat,
    accept_risk,
    assess_controls,
    record_incident,
    revision,
)
from security.auth import SecurityAction, authorize, require_resolved

from .conftest import NOW, V1, Authority, Resolver, provenance


class ExplodingAuthority:
    called = False

    def allows(self, actor: RevisionRef, action: SecurityAction, subject: Id) -> bool:
        del actor, action, subject
        self.called = True
        raise AssertionError("malformed input reached the authority")


class ExplodingResolver:
    called = False

    def resolves(self, reference: RevisionRef) -> bool:
        del reference
        self.called = True
        raise AssertionError("malformed input reached the resolver")


def finding_for(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> Finding:
    return assess_controls(
        threat,
        (control,),
        activity,
        InventoryCoverage.COMPLETE,
        provenance=provenance("finding:workflow-source"),
        timestamp=NOW,
    )


def test_incident_requires_authorization_and_resolved_exact_references(
    threat: Threat,
    activity: SecurityActivity,
    actor: RevisionRef,
) -> None:
    threat_ref = revision(threat)
    resolved = frozenset((actor, threat_ref, activity.actor))
    incident = record_incident(
        id=Id(IdKind.RESULT, "security:incident:1"),
        version=V1,
        provenance=provenance("incident:source"),
        timestamp=NOW,
        status=IncidentStatus.DETECTED,
        summary="A synthetic boundary violation was observed.",
        detected_at=NOW,
        reporter=actor,
        threats=(threat_ref,),
        findings=(),
        artifacts=(),
        activity=activity,
        uncertainty=None,
        authority=Authority(),
        resolver=Resolver(resolved),
    )
    assert incident.reporter == actor
    assert incident.threats == (threat_ref,)
    with pytest.raises(MalformedInputError, match="input provenance"):
        replace(incident, provenance=activity.provenance)


def test_incident_denies_unauthorized_actor(
    threat: Threat,
    activity: SecurityActivity,
    actor: RevisionRef,
) -> None:
    with pytest.raises(AuthorizationError):
        record_incident(
            id=Id(IdKind.RESULT, "security:incident:denied"),
            version=V1,
            provenance=provenance("incident:source"),
            timestamp=NOW,
            status=IncidentStatus.DETECTED,
            summary="Denied transition.",
            detected_at=NOW,
            reporter=actor,
            threats=(revision(threat),),
            findings=(),
            artifacts=(),
            activity=activity,
            uncertainty=None,
            authority=Authority(False),
            resolver=Resolver(frozenset()),
        )


def test_authorization_validates_inputs_before_calling_adapter() -> None:
    authority = ExplodingAuthority()
    with pytest.raises(MalformedInputError, match="actor"):
        authorize(
            authority,
            object(),  # type: ignore[arg-type]
            SecurityAction.RECORD_INCIDENT,
            Id(IdKind.RESULT, "security:incident:malformed"),
        )
    assert authority.called is False


def test_resolution_validates_inputs_before_calling_adapter() -> None:
    resolver = ExplodingResolver()
    with pytest.raises(MalformedInputError, match="references"):
        require_resolved(resolver, (object(),))  # type: ignore[arg-type]
    assert resolver.called is False


def test_unresolved_exact_reference_fails_closed(
    threat: Threat,
    activity: SecurityActivity,
    actor: RevisionRef,
) -> None:
    with pytest.raises(MissingProvenanceError, match="unresolved"):
        record_incident(
            id=Id(IdKind.RESULT, "security:incident:missing-ref"),
            version=V1,
            provenance=provenance("incident:source"),
            timestamp=NOW,
            status=IncidentStatus.DETECTED,
            summary="Missing input reference.",
            detected_at=NOW,
            reporter=actor,
            threats=(revision(threat),),
            findings=(),
            artifacts=(),
            activity=activity,
            uncertainty=None,
            authority=Authority(),
            resolver=Resolver(frozenset((actor, activity.actor))),
        )


def test_risk_acceptance_is_authorized_version_pinned_and_expires(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
    actor: RevisionRef,
) -> None:
    finding = finding_for(threat, control, activity)
    refs = frozenset((actor, revision(threat), revision(finding), activity.actor))
    decision = accept_risk(
        threat,
        finding,
        id=Id(IdKind.DECISION, "security:risk-acceptance:1"),
        version=V1,
        provenance=provenance("risk-decision:source"),
        timestamp=NOW,
        approver=actor,
        rationale="The bounded synthetic demonstration can proceed.",
        conditions=("Do not process production data",),
        expires_at=NOW + timedelta(days=30),
        activity=activity,
        uncertainty=None,
        authority=Authority(),
        resolver=Resolver(refs),
    )
    assert decision.threat == revision(threat)
    assert decision.finding == revision(finding)
    assert decision.expires_at > decision.timestamp
    with pytest.raises(MalformedInputError, match="input provenance"):
        replace(decision, provenance=finding.provenance)
