from __future__ import annotations

from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)

from ai import (
    AuthorizationError,
    ProposalStatus,
    RunStatus,
    SafetySeverity,
    build_proposal,
    content_digest,
)

from .builders import (
    NOW,
    OUTPUT,
    V1,
    Authority,
    Fixture,
    build_fixture,
    citation,
    finding,
    run_for_task,
    validation_outcome,
    validation_submission,
)


def proposal(
    fixture: Fixture,
    *,
    citations=None,
    findings=(),
    output: str | None = OUTPUT,
    authority=None,
    provenance=None,
):
    return build_proposal(
        fixture.candidate,
        fixture.task,
        fixture.ranking,
        fixture.run,
        output,
        (citation(fixture),) if citations is None else citations,
        findings,
        provenance=provenance or fixture.lineage.next_ref("proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=authority or Authority(),
        provenance_resolver=fixture.lineage.store,
    )


def test_cited_output_is_only_pending_human_review_and_preserves_boundaries(
    fixture: Fixture,
) -> None:
    result = proposal(fixture)

    assert result.status is ProposalStatus.PENDING_HUMAN_REVIEW
    assert result.requires_human_review
    assert result.content == OUTPUT
    assert result.output_digest == content_digest(OUTPUT)
    assert result.candidate is fixture.candidate
    assert result.candidate.context is fixture.candidate.context
    assert result.task is fixture.task
    assert result.ranking is fixture.ranking
    assert result.run is fixture.run
    assert result.citations[0].candidate is fixture.ranking.candidates[0]
    assert result.uncertainty is not None
    assert "truth" in result.uncertainty.reason


def test_uncited_completed_output_abstains_and_withholds_content(
    fixture: Fixture,
) -> None:
    result = proposal(fixture, citations=())

    assert result.status is ProposalStatus.ABSTAINED
    assert result.content is None
    assert result.output_digest == fixture.run.output_digest
    assert not result.requires_human_review


def test_blocking_finding_withholds_output_without_claiming_detector_completeness(
    fixture: Fixture,
) -> None:
    blocking = finding(fixture, SafetySeverity.BLOCK)
    result = proposal(fixture, findings=(blocking,))

    assert result.status is ProposalStatus.BLOCKED
    assert result.content is None
    assert result.safety_findings == (blocking,)
    assert result.uncertainty is not None
    assert "coverage remains incomplete" in result.uncertainty.reason
    assert blocking.summary not in repr(blocking)


def test_review_finding_does_not_become_a_truth_or_validation_decision(
    fixture: Fixture,
) -> None:
    review = finding(fixture, SafetySeverity.REVIEW)
    result = proposal(fixture, findings=(review,))

    assert result.status is ProposalStatus.PENDING_HUMAN_REVIEW
    assert result.requires_human_review
    assert not hasattr(result, "truth")
    assert not hasattr(result, "validated")


@pytest.mark.parametrize("status", (RunStatus.ABSTAINED, RunStatus.FAILED))
def test_noncompleted_run_abstains_without_output(status: RunStatus) -> None:
    fixture = build_fixture(run_status=status)
    result = proposal(fixture, citations=(), output=None)

    assert result.status is ProposalStatus.ABSTAINED
    assert result.content is None
    assert result.output_digest is None


def test_validation_submission_is_supported_without_losing_candidate_context(
    fixture: Fixture,
) -> None:
    submission = validation_submission(fixture)
    run = run_for_task(fixture, submission)
    trace = citation(fixture)
    result = build_proposal(
        fixture.candidate,
        submission,
        fixture.ranking,
        run,
        fixture.output,
        (trace,),
        (),
        provenance=fixture.lineage.next_ref("validation-proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=Authority(),
        provenance_resolver=fixture.lineage.store,
    )

    assert result.task is submission
    assert result.candidate is submission.candidate
    assert result.candidate.context is submission.candidate.context
    assert result.status is ProposalStatus.PENDING_HUMAN_REVIEW


def test_validation_outcome_remains_procedural_input_not_machine_truth(
    fixture: Fixture,
) -> None:
    outcome = validation_outcome(fixture)
    run = run_for_task(fixture, outcome)
    result = build_proposal(
        fixture.candidate,
        outcome,
        fixture.ranking,
        run,
        fixture.output,
        (citation(fixture),),
        (),
        provenance=fixture.lineage.next_ref("outcome-proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=Authority(),
        provenance_resolver=fixture.lineage.store,
    )

    assert result.task is outcome
    assert result.status is ProposalStatus.PENDING_HUMAN_REVIEW
    assert result.requires_human_review
    assert not hasattr(result, "truth")


def test_apparent_contradiction_language_cannot_bypass_human_review(
    fixture: Fixture,
) -> None:
    output = "These differently framed records may appear contradictory."
    altered = replace(fixture.run, output_digest=content_digest(output))
    trace = replace(
        citation(fixture),
        statement_digest=content_digest(output),
    )
    result = build_proposal(
        fixture.candidate,
        fixture.task,
        fixture.ranking,
        altered,
        output,
        (trace,),
        (),
        provenance=fixture.lineage.next_ref("framed-proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=Authority(),
        provenance_resolver=fixture.lineage.store,
    )

    assert result.status is ProposalStatus.PENDING_HUMAN_REVIEW
    assert result.candidate.context is fixture.candidate.context
    assert not hasattr(result, "contradiction")


def test_output_digest_tampering_is_adversarial(fixture: Fixture) -> None:
    with pytest.raises(AdversarialInputError, match="output digest"):
        proposal(fixture, output="different model output")


def test_fabricated_or_mismatched_citation_is_adversarial(
    fixture: Fixture,
) -> None:
    trace = citation(fixture)
    with pytest.raises(AdversarialInputError, match="exact model output"):
        proposal(
            fixture,
            citations=(replace(trace, statement_digest=content_digest("other")),),
        )

    fabricated = replace(
        trace.candidate,
        id=Id(IdKind.CANDIDATE, "fabricated-citation"),
        node=Id(IdKind.NODE, "fabricated-node"),
    )
    with pytest.raises(AdversarialInputError, match="exact member"):
        proposal(fixture, citations=(replace(trace, candidate=fabricated),))


def test_citation_replay_is_adversarial(fixture: Fixture) -> None:
    trace = citation(fixture)
    with pytest.raises(AdversarialInputError, match="replay"):
        proposal(fixture, citations=(trace, trace))


def test_authorization_happens_at_the_proposal_boundary(fixture: Fixture) -> None:
    with pytest.raises(AuthorizationError):
        proposal(fixture, authority=Authority(allowed=False))


def test_missing_nested_or_result_provenance_is_typed(fixture: Fixture) -> None:
    missing = ProvenanceRef(Id(IdKind.PROVENANCE, "missing-ai-provenance"))
    with pytest.raises(MissingProvenanceError, match="missing-ai-provenance"):
        proposal(fixture, provenance=missing)

    missing_context = replace(fixture.candidate.context, provenance=missing)
    altered_candidate = replace(fixture.candidate, context=missing_context)
    altered_run = replace(
        fixture.run,
        candidate_provenance=altered_candidate.provenance,
    )
    with pytest.raises(MissingProvenanceError, match="missing-ai-provenance"):
        build_proposal(
            altered_candidate,
            fixture.task,
            fixture.ranking,
            altered_run,
            fixture.output,
            (citation(fixture),),
            (),
            provenance=fixture.lineage.next_ref("nested-proposal"),
            timestamp=NOW,
            method="ceg.ai.citation-gated-proposal-v1",
            method_version=V1,
            authority=Authority(),
            provenance_resolver=fixture.lineage.store,
        )


def test_external_text_is_bounded_and_control_free(fixture: Fixture) -> None:
    oversized = "x" * 32_769
    oversized_run = replace(fixture.run, output_digest=content_digest(oversized))
    with pytest.raises(ResourceLimitError, match="32768"):
        build_proposal(
            fixture.candidate,
            fixture.task,
            fixture.ranking,
            oversized_run,
            oversized,
            (),
            (),
            provenance=fixture.lineage.next_ref("oversized-proposal"),
            timestamp=NOW,
            method="ceg.ai.citation-gated-proposal-v1",
            method_version=V1,
            authority=Authority(),
            provenance_resolver=fixture.lineage.store,
        )
    controlled = "unsafe\u202eoutput"
    controlled_run = replace(fixture.run, output_digest=content_digest(controlled))
    with pytest.raises(MalformedInputError, match="control"):
        build_proposal(
            fixture.candidate,
            fixture.task,
            fixture.ranking,
            controlled_run,
            controlled,
            (),
            (),
            provenance=fixture.lineage.next_ref("control-proposal"),
            timestamp=NOW,
            method="ceg.ai.citation-gated-proposal-v1",
            method_version=V1,
            authority=Authority(),
            provenance_resolver=fixture.lineage.store,
        )


def test_manual_status_or_content_drift_is_rejected(fixture: Fixture) -> None:
    result = proposal(fixture)
    with pytest.raises(MalformedInputError, match="derived"):
        replace(result, status=ProposalStatus.BLOCKED)
    with pytest.raises(MalformedInputError, match="output digest"):
        replace(result, content="forged review content")
    abstained = proposal(fixture, citations=())
    with pytest.raises(MalformedInputError, match="withheld"):
        replace(abstained, content="laundered uncited output")


def test_wrong_task_candidate_pair_is_rejected(fixture: Fixture) -> None:
    wrong = replace(
        fixture.candidate,
        id=Id(IdKind.CLAIM, "wrong-ai-candidate"),
    )
    with pytest.raises(MalformedInputError, match="exact proposed claim"):
        build_proposal(
            wrong,
            fixture.task,
            fixture.ranking,
            fixture.run,
            fixture.output,
            (),
            (),
            provenance=fixture.lineage.next_ref("wrong-task-proposal"),
            timestamp=NOW,
            method="ceg.ai.citation-gated-proposal-v1",
            method_version=Version(1),
            authority=Authority(),
            provenance_resolver=fixture.lineage.store,
        )


def test_unsupported_task_module_is_a_typed_failure(fixture: Fixture) -> None:
    with pytest.raises(UnsupportedSemanticsError, match="NoveltyAssessment"):
        build_proposal(
            fixture.candidate,
            fixture.ranking,  # type: ignore[arg-type]
            fixture.ranking,
            fixture.run,
            fixture.output,
            (),
            (),
            provenance=fixture.lineage.next_ref("unsupported-task-proposal"),
            timestamp=NOW,
            method="ceg.ai.citation-gated-proposal-v1",
            method_version=V1,
            authority=Authority(),
            provenance_resolver=fixture.lineage.store,
        )
