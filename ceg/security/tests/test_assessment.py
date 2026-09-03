from __future__ import annotations

from dataclasses import replace

import pytest
from core import AdversarialInputError, IdKind

from security import (
    Control,
    ControlState,
    Finding,
    FindingOutcome,
    InventoryCoverage,
    SecurityActivity,
    Threat,
    assess_controls,
)

from .conftest import NOW, V2, make_control, provenance, ref


def assess(
    threat: Threat,
    controls: tuple[Control, ...],
    activity: SecurityActivity,
    coverage: InventoryCoverage,
) -> Finding:
    return assess_controls(
        threat,
        controls,
        activity,
        coverage,
        provenance=provenance("finding:derived-source"),
        timestamp=NOW,
    )


def test_declared_control_is_not_reported_as_evidenced(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> None:
    finding = assess(threat, (control,), activity, InventoryCoverage.COMPLETE)
    assert finding.outcome is FindingOutcome.CONTROL_DECLARED
    assert finding.controls[0].version == control.version
    assert finding.uncertainty is not None
    assert "unverified" in finding.uncertainty.reason


def test_verified_control_reports_evidence_presence_not_effectiveness(
    threat: Threat,
    activity: SecurityActivity,
) -> None:
    control = make_control(
        threat,
        state=ControlState.VERIFIED,
        evidence=(ref("evidence:verification:1", kind=IdKind.EVIDENCE),),
    )
    finding = assess(threat, (control,), activity, InventoryCoverage.COMPLETE)
    assert finding.outcome is FindingOutcome.CONTROL_EVIDENCED
    assert finding.uncertainty is not None
    assert "does not prove" in finding.uncertainty.reason


def test_evidenced_outcome_preserves_all_active_exact_controls(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> None:
    evidenced = make_control(
        threat,
        suffix="verified",
        state=ControlState.VERIFIED,
        evidence=(ref("evidence:verification:2", kind=IdKind.EVIDENCE),),
    )
    finding = assess(
        threat,
        (control, evidenced),
        activity,
        InventoryCoverage.COMPLETE,
    )
    assert finding.outcome is FindingOutcome.CONTROL_EVIDENCED
    assert {value.id for value in finding.controls} == {control.id, evidenced.id}


def test_complete_inventory_can_report_gap(
    threat: Threat,
    activity: SecurityActivity,
) -> None:
    finding = assess(threat, (), activity, InventoryCoverage.COMPLETE)
    assert finding.outcome is FindingOutcome.GAP
    assert finding.controls == ()


def test_incomplete_inventory_abstains(
    threat: Threat,
    activity: SecurityActivity,
) -> None:
    finding = assess(threat, (), activity, InventoryCoverage.INCOMPLETE)
    assert finding.outcome is FindingOutcome.UNKNOWN
    assert finding.uncertainty is not None


def test_exact_threat_revision_is_required(
    threat: Threat,
    activity: SecurityActivity,
) -> None:
    later = replace(threat, version=V2)
    old_control = make_control(threat)
    finding = assess(later, (old_control,), activity, InventoryCoverage.COMPLETE)
    assert finding.outcome is FindingOutcome.GAP


def test_finding_identity_is_deterministic(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> None:
    one = assess(threat, (control,), activity, InventoryCoverage.COMPLETE)
    two = assess(threat, (control,), activity, InventoryCoverage.COMPLETE)
    assert one == two


def test_duplicate_control_revision_is_adversarial(
    threat: Threat,
    control: Control,
    activity: SecurityActivity,
) -> None:
    with pytest.raises(AdversarialInputError, match="duplicate"):
        assess(threat, (control, control), activity, InventoryCoverage.COMPLETE)
