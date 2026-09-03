"""Context asset through security, storage, and API boundary regression."""

from datetime import datetime, timezone

from api import Field, JSONObject, ResourceRevision, project_resource, resource_document
from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from ontology import Property
from security import (
    Control,
    ControlKind,
    ControlState,
    FindingOutcome,
    InventoryCoverage,
    RevisionRef,
    SecurityActivity,
    Severity,
    Threat,
    ThreatClass,
    assess_controls,
)
from storage import InMemoryRepositoryAdapter, Record

NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def revision(value: object) -> RevisionRef:
    assert hasattr(value, "id")
    assert hasattr(value, "version")
    assert hasattr(value, "provenance")
    return RevisionRef(value.id, value.version, value.provenance)


def test_security_finding_preserves_context_asset_through_storage_and_api() -> None:
    vocabulary = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "security-jurisdiction"),
        version=Version(2),
        provenance=provenance("security:vocabulary-source"),
        timestamp=NOW,
        label="jurisdiction",
    )
    context = Context(
        id=Id(IdKind.CONTEXT, "security:context:regulated-evaluation"),
        version=Version(4),
        provenance=provenance("security:context-source"),
        timestamp=NOW,
        dimensions=(Dimension(vocabulary, "synthetic-test-region"),),
    )
    actor = RevisionRef(
        Id(IdKind.AGENT, "security:agent:reviewer"),
        V1,
        provenance("security:reviewer-source"),
    )
    activity = SecurityActivity(
        id=Id(IdKind.ACTIVITY, "security:activity:integration"),
        version=V1,
        provenance=provenance("security:activity-source"),
        timestamp=NOW,
        method="structural-control-inventory",
        method_version=V1,
        actor=actor,
    )
    threat = Threat(
        id=Id(IdKind.ENTITY, "security:threat:context-disclosure"),
        version=V1,
        provenance=provenance("security:threat-source"),
        timestamp=NOW,
        threat_class=ThreatClass.GOVERNANCE,
        title="Context-specific material crosses its declared boundary",
        asset=revision(context),
        trust_boundary="Declared context to an external projection",
        attacker="A client requesting material outside the declared context",
        attack="Request an external projection without the context revision",
        impact="The scoped material may be interpreted outside its conditions",
        severity=Severity.HIGH,
        residual_risk="Application authorization remains independently required",
    )
    control = Control(
        id=Id(IdKind.ENTITY, "security:control:context-pin"),
        version=V1,
        provenance=provenance("security:control-source"),
        timestamp=NOW,
        title="Pin the exact context revision",
        kind=ControlKind.PREVENT,
        state=ControlState.IMPLEMENTED,
        owner=actor,
        threats=(revision(threat),),
        description="Carry the exact context identity, version, and provenance.",
    )
    finding = assess_controls(
        threat,
        (control,),
        activity,
        InventoryCoverage.COMPLETE,
        provenance=provenance("security:finding-source"),
        timestamp=NOW,
    )

    repository = InMemoryRepositoryAdapter()
    stored = Record(
        finding.id,
        finding.version,
        finding.provenance,
        finding.timestamp,
        finding,
    )
    repository.append_record(stored)
    replay = repository.record(finding.id, finding.version)
    assert replay is not None
    assert replay.payload.threat == revision(threat)
    assert threat.asset == revision(context)

    context_revision = ResourceRevision(context.id, context.version, context.provenance)
    dto = project_resource(
        finding,
        schema_version=V1,
        fields=JSONObject(
            (
                Field("outcome", finding.outcome.value),
                Field(
                    "threat_revision", f"{finding.threat.id}@{finding.threat.version}"
                ),
            )
        ),
        context=context_revision,
        uncertainty=finding.uncertainty.reason if finding.uncertainty else None,
    )
    document = resource_document(dto)
    assert finding.outcome is FindingOutcome.CONTROL_DECLARED
    assert document["context"]["version"]["major"] == 4
    assert dto.provenance == finding.provenance
    assert dto.context == context_revision
