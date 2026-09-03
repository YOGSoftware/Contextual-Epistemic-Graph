from dataclasses import replace

import pytest
from conftest import (
    V1,
    Authority,
    LineageFixture,
    agent,
    assignment_record,
    submission_record,
    upstream_inputs,
    workflow_activity,
)
from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
)
from provenance import AgentRef

from validation import (
    InvalidTransitionError,
    ReviewVerdict,
    ValidationAction,
    assign,
    record_review,
    submit,
)


def test_untrusted_control_text_and_oversized_rationale_are_rejected():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(lineage, submission, reviewer, value="security")
    with pytest.raises(MalformedInputError, match="control"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.SUPPORTS,
            "unsafe\u202ereason",
            0.5,
            (),
            (),
            (),
            workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "control"),
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(ResourceLimitError, match="8192"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.SUPPORTS,
            "x" * 8_193,
            0.5,
            (),
            (),
            (),
            workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "oversize"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_wrong_activity_action_is_a_typed_transition_failure():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    coordinator = agent(lineage, "coordinator")
    with pytest.raises(InvalidTransitionError, match="assign"):
        assign(
            submission,
            reviewer,
            (),
            True,
            workflow_activity(
                lineage, ValidationAction.AGGREGATE, coordinator, "wrong-action"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_unrecorded_actor_revision_is_rejected_even_with_resolvable_anchor():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, dependence, reasoning = upstream_inputs(
        lineage
    )
    fake_id = Id(IdKind.AGENT, "fabricated-agent")
    fake = AgentRef(
        id=fake_id,
        agent=fake_id,
        version=V1,
        provenance=lineage.next_ref("fabricated-agent-anchor"),
        label="fabricated",
    )
    activity = workflow_activity(lineage, ValidationAction.SUBMIT, author, "actor")
    activity = replace(activity, actor=fake)
    with pytest.raises(MissingProvenanceError, match="unrecorded agent"):
        submit(
            candidate,
            novelty,
            evidence,
            assessments,
            dependence,
            reasoning,
            (author,),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )


def test_nested_context_vocabulary_provenance_must_resolve():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessments, dependence, reasoning = upstream_inputs(
        lineage
    )
    dimension = candidate.context.dimensions[0]
    bad_property = replace(
        dimension.property,
        provenance=ProvenanceRef(Id(IdKind.PROVENANCE, "unrecorded-property")),
    )
    bad_context = replace(
        candidate.context,
        dimensions=(replace(dimension, property=bad_property),),
    )
    bad_candidate = replace(candidate, context=bad_context)
    with pytest.raises(MissingProvenanceError, match="unresolved"):
        submit(
            bad_candidate,
            novelty,
            evidence,
            assessments,
            dependence,
            reasoning,
            (author,),
            workflow_activity(lineage, ValidationAction.SUBMIT, author, "nested"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_submission_author_count_is_bounded_before_duplicate_analysis():
    lineage = LineageFixture.create()
    author = agent(lineage, "author")
    inputs = upstream_inputs(lineage)
    with pytest.raises(ResourceLimitError, match="256"):
        submit(
            *inputs,
            (author,) * 257,
            workflow_activity(lineage, ValidationAction.SUBMIT, author, "many-authors"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_malformed_reference_collections_produce_typed_failures():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "reviewer")
    assignment = assignment_record(lineage, submission, reviewer, value="malformed")
    with pytest.raises(MalformedInputError, match="evidence_considered"):
        record_review(
            submission,
            assignment,
            ReviewVerdict.SUPPORTS,
            "Rationale",
            0.5,
            (),
            None,  # type: ignore[arg-type]
            (),
            workflow_activity(lineage, ValidationAction.REVIEW, reviewer, "malformed"),
            authority=Authority(),
            provenance=lineage.store,
        )
