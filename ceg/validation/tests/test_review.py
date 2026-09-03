from dataclasses import FrozenInstanceError

import pytest
from conftest import (
    Authority,
    LineageFixture,
    agent,
    assignment_record,
    submission_record,
    workflow_activity,
)
from core import Id, IdKind, MalformedInputError

from validation import (
    AssignmentStatus,
    AuthorizationError,
    ConflictKind,
    InvalidTransitionError,
    ReviewVerdict,
    RevisionRef,
    ValidationAction,
    assign,
    record_review,
)


def test_author_and_disclosed_conflicts_are_surfaced_as_exclusion():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    submission = submission_record(lineage, author=author)
    coordinator = agent(lineage, "coordinator")
    assignment = assign(
        submission,
        author,
        (ConflictKind.FINANCIAL,),
        True,
        workflow_activity(lineage, ValidationAction.ASSIGN, coordinator, "conflict"),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert assignment.status is AssignmentStatus.EXCLUDED
    assert assignment.conflicts == (ConflictKind.AUTHOR, ConflictKind.FINANCIAL)
    assert assignment.uncertainty is not None


def test_independence_must_be_attested_for_eligible_assignment():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(
        lineage, submission, reviewer, value="not-independent", independent=False
    )
    assert assignment.status is AssignmentStatus.EXCLUDED


def test_review_preserves_reviewer_rationale_confidence_and_inputs():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(lineage, submission, reviewer, value="eligible")
    evidence_refs = tuple(
        RevisionRef(item.id, item.version) for item in submission.evidence
    )
    reasoning_refs = tuple(
        RevisionRef(item.id, item.version) for item in submission.reasoning
    )
    result = record_review(
        submission,
        assignment,
        ReviewVerdict.SUPPORTS,
        "Methods and evidence are adequate within the stated context.",
        0.73,
        (Id(IdKind.ONTOLOGY_TERM, "oncology"),),
        evidence_refs,
        reasoning_refs,
        workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "review"),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert result.reviewer == reviewer
    assert result.assignment == assignment
    assert result.evidence_considered == evidence_refs
    assert result.reasoning_considered == reasoning_refs
    assert result.confidence == 0.73
    with pytest.raises(FrozenInstanceError):
        result.rationale = "changed"  # type: ignore[misc]


def test_excluded_assignment_cannot_review():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(
        lineage,
        submission,
        reviewer,
        value="excluded",
        conflicts=(ConflictKind.COLLABORATION,),
    )
    with pytest.raises(InvalidTransitionError, match="excluded"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.ABSTAIN,
            "Conflict prevents independent judgment.",
            None,
            (),
            (),
            (),
            workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "bad"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_only_assigned_actor_can_record_review():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    intruder = agent(lineage, "intruder")
    assignment = assignment_record(lineage, submission, reviewer, value="assigned")
    with pytest.raises(AuthorizationError, match="assigned reviewer"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.REJECTS,
            "Rationale",
            0.6,
            (),
            (),
            (),
            workflow_activity(lineage, ValidationAction.REVIEW, intruder, "intruder"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_review_rejects_out_of_submission_evidence_and_bad_confidence():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(lineage, submission, reviewer, value="eligible")
    activity = workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "bad-ref")
    with pytest.raises(InvalidTransitionError, match="outside"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.SUPPORTS,
            "Rationale",
            0.5,
            (),
            (RevisionRef(Id(IdKind.RESULT, "not-submitted"), submission.version),),
            (),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    activity = workflow_activity(
        lineage, ValidationAction.REVIEW, reviewer, "bad-score"
    )
    with pytest.raises(MalformedInputError, match="confidence"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.SUPPORTS,
            "Rationale",
            1.1,
            (),
            (),
            (),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
