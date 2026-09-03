"""Durable storage integration for the bounded reputation v1 contract."""

from datetime import datetime, timezone

from core import Id, IdKind, ProvenanceRef, Version
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from reputation import (
    DecayPolicy,
    DomainProfile,
    EstimateReason,
    EstimateStatus,
    ReliabilityEstimate,
    ReputationAction,
    ReputationActivity,
    build_profile,
    estimate_reliability,
)
from reputation import Uncertainty as ReputationUncertainty
from storage import (
    CodecRegistry,
    ExplicitDomainJsonCodec,
    Principal,
    Record,
    RoleAuthorizationPolicy,
    SQLiteRepositoryAdapter,
    StorageAction,
)

NOW = datetime(2026, 8, 29, tzinfo=timezone.utc)
V1 = Version(1)


class AllowAllReputationActions:
    def allows(self, actor: AgentRef, action: object, subject: Id) -> bool:
        del actor, action, subject
        return True


def _anchor(lineage: InMemoryLineageStore, value: str) -> ProvenanceRef:
    reference = ProvenanceRef(Id(IdKind.PROVENANCE, value))
    lineage.append_anchor(
        ProvenanceAnchor(
            id=reference.record,
            version=V1,
            label=value,
            timestamp=NOW,
        )
    )
    return reference


def _agent(
    lineage: InMemoryLineageStore,
    value: str,
    provenance: ProvenanceRef,
) -> AgentRef:
    identity = Id(IdKind.AGENT, value)
    return lineage.append_agent(
        AgentRef(
            id=identity,
            version=V1,
            provenance=provenance,
            timestamp=NOW,
            agent=identity,
            label=value,
        )
    )


def _activity(
    action: ReputationAction,
    value: str,
    provenance: ProvenanceRef,
    actor: AgentRef,
) -> ReputationActivity:
    return ReputationActivity(
        id=Id(IdKind.ACTIVITY, value),
        version=V1,
        provenance=provenance,
        timestamp=NOW,
        action=action,
        method=f"ceg.reputation.{action.value}-v1",
        actor=actor,
    )


def _codec() -> ExplicitDomainJsonCodec:
    return ExplicitDomainJsonCodec(
        name="ceg.reputation-json",
        version=1,
        types={
            "provenance.agent": AgentRef,
            "reputation.decay": DecayPolicy,
            "reputation.estimate-reason": EstimateReason,
            "reputation.estimate-status": EstimateStatus,
            "reputation.profile": DomainProfile,
            "reputation.estimate": ReliabilityEstimate,
            "reputation.uncertainty": ReputationUncertainty,
        },
    )


def test_reputation_estimate_survives_explicit_codec_and_sqlite_restart(tmp_path):
    lineage = InMemoryLineageStore()
    subject = _agent(lineage, "reputation-subject", _anchor(lineage, "subject"))
    coordinator = _agent(
        lineage,
        "reputation-coordinator",
        _anchor(lineage, "coordinator"),
    )
    domain = Id(IdKind.ONTOLOGY_TERM, "reputation-domain")
    authority = AllowAllReputationActions()
    profile = build_profile(
        subject,
        domain,
        V1,
        (),
        _activity(
            ReputationAction.BUILD_PROFILE,
            "reputation-profile-activity",
            _anchor(lineage, "profile-activity"),
            coordinator,
        ),
        authority=authority,
        provenance=lineage,
    )
    estimate = estimate_reliability(
        profile,
        _activity(
            ReputationAction.ESTIMATE,
            "reputation-estimate-activity",
            _anchor(lineage, "estimate-activity"),
            coordinator,
        ),
        authority=authority,
        provenance=lineage,
    )
    record = Record(
        id=estimate.id,
        version=estimate.version,
        provenance=estimate.provenance,
        timestamp=estimate.timestamp,
        payload=estimate,
    )
    path = tmp_path / "reputation.sqlite3"
    policy = RoleAuthorizationPolicy({"writer": frozenset(StorageAction)})
    principal = Principal("integration-user", ("writer",))

    with (
        SQLiteRepositoryAdapter(
            path,
            principal=principal,
            authorization=policy,
            codecs=CodecRegistry(_codec()),
        ) as store,
        store.transaction(),
    ):
        assert store.append_record(record) == record

    with SQLiteRepositoryAdapter(
        path,
        principal=principal,
        authorization=policy,
        codecs=CodecRegistry(_codec()),
    ) as store:
        restored = store.record(estimate.id, estimate.version)
        assert restored == record
        assert restored is not None
        restored_estimate = restored.payload
        assert restored_estimate.profile == profile
        assert restored_estimate.subject == subject
        assert restored_estimate.domain == domain
        assert restored_estimate.domain_version == V1
        assert restored_estimate.status is EstimateStatus.ABSTAIN
        assert restored_estimate.reason is EstimateReason.NO_EVENTS
        assert restored_estimate.uncertainty == estimate.uncertainty
        assert restored_estimate.provenance == estimate.provenance
