from __future__ import annotations

from dataclasses import replace

import pytest
from core import Id, IdKind, MalformedInputError, ResourceLimitError
from economics import MechanismKind, MechanismSpec
from economics import Uncertainty as EconomicsUncertainty

from governance import (
    DecisionReason,
    GovernanceAction,
    GovernanceSignal,
    PolicyRule,
    PolicyStatus,
    ProposalKind,
    Uncertainty,
    derive_decision_reasons,
    publish_policy,
    submit_proposal,
)

from .builders import NOW, V1, Authority, Lineage, activity, agent, policy


def test_policy_is_explicitly_manual_nonexecuting_and_uncertain(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    record = policy(lineage, coordinator)
    assert record.publisher is coordinator
    assert record.rule is PolicyRule.MANUAL_RATIFICATION
    assert record.status is PolicyStatus.ACTIVE
    assert not record.automatic_execution
    assert not record.truth_voting
    assert not record.treasury_execution
    assert record.appeals_enabled
    assert record.uncertainty is not None


def test_policy_rejects_tampering_and_resource_exhaustion(lineage: Lineage) -> None:
    coordinator = agent(lineage, "coordinator")
    record = policy(lineage, coordinator)
    with pytest.raises(MalformedInputError, match="automatic_execution"):
        replace(record, automatic_execution=True)
    with pytest.raises(MalformedInputError, match="publisher"):
        replace(record, publisher="coordinator")  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError, match="truth_voting"):
        replace(record, truth_voting=True)
    with pytest.raises(ResourceLimitError, match="max_votes"):
        publish_policy(
            10_001,
            0,
            activity(
                lineage,
                GovernanceAction.PUBLISH_POLICY,
                coordinator,
                "oversized",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_ontology_proposals_require_exact_target_and_migration_plan(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    current = policy(lineage, coordinator)
    with pytest.raises(MalformedInputError, match="ontology identity"):
        submit_proposal(
            ProposalKind.ONTOLOGY,
            Id(IdKind.RESULT, "not-ontology"),
            V1,
            "Ontology proposal",
            "Change a vocabulary definition",
            current,
            activity(
                lineage,
                GovernanceAction.SUBMIT_PROPOSAL,
                coordinator,
                "wrong-target",
            ),
            migration_plan="Migrate exact references before activation",
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(MalformedInputError, match="migration plan"):
        submit_proposal(
            ProposalKind.ONTOLOGY,
            Id(IdKind.ONTOLOGY_TERM, "term"),
            V1,
            "Ontology proposal",
            "Change a vocabulary definition",
            current,
            activity(
                lineage,
                GovernanceAction.SUBMIT_PROPOSAL,
                coordinator,
                "missing-plan",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_treasury_proposal_preserves_no_transfer_economics_input(
    lineage: Lineage,
) -> None:
    coordinator = agent(lineage, "coordinator")
    current = policy(lineage, coordinator)
    economics_provenance = lineage.next_ref("economics-mechanism")
    mechanism = MechanismSpec(
        id=Id(IdKind.PROPOSAL, "no-transfer-mechanism"),
        version=V1,
        provenance=economics_provenance,
        timestamp=NOW,
        uncertainty=EconomicsUncertainty("No value or transfer authority exists"),
        kind=MechanismKind.NO_TRANSFER_CONTROL,
        budget_units=0,
        asset=None,
        seed=1,
        max_events=10,
        activity=Id(IdKind.ACTIVITY, "economics-mechanism-activity"),
        method="ceg.economics.no-transfer-v1",
    )
    proposal = submit_proposal(
        ProposalKind.TREASURY,
        Id(IdKind.RESULT, "treasury-target"),
        V1,
        "Treasury proposal",
        "Evaluate an exact economics control without moving funds",
        current,
        activity(
            lineage,
            GovernanceAction.SUBMIT_PROPOSAL,
            coordinator,
            "treasury",
        ),
        economics_inputs=(mechanism,),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert proposal.economics_inputs == (mechanism,)
    reasons = derive_decision_reasons(
        ProposalKind.TREASURY,
        (GovernanceSignal.ECONOMICS_NO_TRANSFER,),
    )
    assert DecisionReason.ECONOMICS_PROVIDES_NO_TRANSFER in reasons
    assert DecisionReason.TREASURY_EXECUTION_UNAVAILABLE in reasons


def test_structured_reason_classifier_rejects_malformed_signals() -> None:
    with pytest.raises(MalformedInputError):
        derive_decision_reasons("protocol", ())  # type: ignore[arg-type]
    with pytest.raises(MalformedInputError, match="unique"):
        derive_decision_reasons(
            ProposalKind.PROTOCOL,
            (
                GovernanceSignal.NO_ELIGIBLE_VOTES,
                GovernanceSignal.NO_ELIGIBLE_VOTES,
            ),
        )


def test_uncertainty_rejects_untrusted_control_text() -> None:
    with pytest.raises(MalformedInputError, match="control"):
        Uncertainty("hidden\u202econtent")
