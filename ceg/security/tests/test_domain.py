from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from datetime import datetime

import pytest
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
)

from security import (
    Control,
    ControlState,
    FindingOutcome,
    InventoryCoverage,
    RevisionRef,
    SecurityActivity,
    Threat,
    ThreatClass,
)
from security.domain import Finding

from .conftest import NOW, V1, make_control, provenance, ref


def test_records_are_immutable_and_carry_exact_asset_revision(threat: Threat) -> None:
    assert threat.asset.version == V1
    assert threat.asset.provenance == provenance("ai:proposal:42:source")
    with pytest.raises(FrozenInstanceError):
        threat.title = "changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"id": Id(IdKind.ENTITY, "threat:no-namespace")}, "namespace"),
        ({"title": "bad\ntext"}, "control characters"),
        ({"timestamp": datetime(2026, 8, 31)}, "UTC"),
        ({"threat_class": "ai"}, "ThreatClass"),
    ],
)
def test_threat_rejects_malformed_untrusted_inputs(
    threat: Threat,
    change: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(MalformedInputError, match=message):
        replace(threat, **change)  # type: ignore[arg-type]


def test_verified_control_requires_evidence(threat: Threat) -> None:
    with pytest.raises(MalformedInputError, match="requires evidence"):
        make_control(threat, state=ControlState.VERIFIED)


def test_control_rejects_non_threat_reference(threat: Threat) -> None:
    control = make_control(threat)
    with pytest.raises(MalformedInputError, match="security:threat"):
        replace(control, threats=(ref("ordinary-entity"),))


def test_collection_limit_is_typed(threat: Threat) -> None:
    control = make_control(threat)
    with pytest.raises(ResourceLimitError):
        replace(control, audit_requirements=tuple(str(index) for index in range(1_025)))


def test_finding_rejects_false_gap(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> None:
    with pytest.raises(MalformedInputError, match="no active controls"):
        Finding(
            id=Id(IdKind.RESULT, "security:finding:false-gap"),
            version=V1,
            provenance=provenance("finding:source"),
            timestamp=NOW,
            threat=ref(
                threat.id.value,
                version=threat.version,
                source="security:threat:source",
            ),
            controls=(
                ref(control.id.value, source="security:control:isolation:source"),
            ),
            outcome=FindingOutcome.GAP,
            coverage=InventoryCoverage.COMPLETE,
            activity=activity,
            detail="Incorrect direct construction.",
        )


def test_enum_has_no_numeric_truth_or_risk_score() -> None:
    assert {value.value for value in FindingOutcome} == {
        "control_evidenced",
        "control_declared",
        "gap",
        "unknown",
    }
    assert ThreatClass.AI.value == "ai"


def test_revision_reference_reports_missing_provenance() -> None:
    with pytest.raises(MissingProvenanceError):
        RevisionRef(Id(IdKind.ENTITY, "asset"), V1, None)  # type: ignore[arg-type]
