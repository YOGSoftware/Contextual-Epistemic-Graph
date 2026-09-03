from dataclasses import FrozenInstanceError, replace

import pytest
from conftest import (
    Authority,
    LineageFixture,
    agent,
    upstream_inputs,
    workflow_activity,
)
from core import Id, IdKind, MalformedInputError, MissingProvenanceError
from evidence import EvidenceBearing

from validation import (
    AuthorizationError,
    PreScreenFlag,
    PreScreenStatus,
    ValidationAction,
    submit,
)


def test_submission_preserves_full_upstream_records_and_exact_context():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, dependence, reasoning = upstream_inputs(
        lineage
    )
    result = submit(
        candidate,
        novelty,
        evidence,
        assessments,
        dependence,
        reasoning,
        (author,),
        workflow_activity(lineage, ValidationAction.SUBMIT, author, "normal"),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert result.status is PreScreenStatus.CLEAR
    assert result.flags == ()
    assert result.candidate == candidate
    assert result.candidate.context == reasoning[0].context
    assert result.novelty == novelty
    assert result.evidence == evidence
    assert result.evidence_assessments == assessments
    assert result.dependence == dependence
    assert result.reasoning == reasoning
    assert result.id.kind is IdKind.PROPOSAL
    with pytest.raises(FrozenInstanceError):
        result.status = PreScreenStatus.FLAGGED  # type: ignore[misc]


def test_pre_screen_flags_missing_and_unknown_inputs_without_truth_decision():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, _, _ = upstream_inputs(lineage)
    unknown = replace(assessments[0], bearing=EvidenceBearing.UNKNOWN)
    result = submit(
        candidate,
        novelty,
        evidence,
        (unknown,),
        None,
        (),
        (author,),
        workflow_activity(lineage, ValidationAction.SUBMIT, author, "flagged"),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert result.status is PreScreenStatus.FLAGGED
    assert result.flags == (
        PreScreenFlag.EVIDENCE_UNKNOWN,
        PreScreenFlag.MISSING_DEPENDENCE_ASSESSMENT,
        PreScreenFlag.NO_REASONING,
    )
    assert result.uncertainty is not None


def test_submission_rejects_cross_claim_evidence():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, dependence, reasoning = upstream_inputs(
        lineage
    )
    mismatched = replace(evidence[0], claim=Id(IdKind.CLAIM, "other"))
    with pytest.raises(MalformedInputError, match="candidate claim"):
        submit(
            candidate,
            novelty,
            (mismatched,),
            assessments,
            dependence,
            reasoning,
            (author,),
            workflow_activity(lineage, ValidationAction.SUBMIT, author, "bad"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_submission_requires_resolvable_provenance():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, dependence, reasoning = upstream_inputs(
        lineage
    )
    bad = replace(candidate, provenance=lineage.ref("will-be-replaced"))
    # Replace with a well-formed but unresolved anchor reference.
    bad = replace(
        bad,
        provenance=type(bad.provenance)(Id(IdKind.PROVENANCE, "unrecorded")),
    )
    with pytest.raises(MissingProvenanceError, match="unresolved"):
        submit(
            bad,
            novelty,
            evidence,
            assessments,
            dependence,
            reasoning,
            (author,),
            workflow_activity(lineage, ValidationAction.SUBMIT, author, "missing"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_authorization_is_checked_before_submission():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    inputs = upstream_inputs(lineage)
    with pytest.raises(AuthorizationError):
        submit(
            *inputs,
            (author,),
            workflow_activity(lineage, ValidationAction.SUBMIT, author, "denied"),
            authority=Authority((ValidationAction.SUBMIT,)),
            provenance=lineage.store,
        )
