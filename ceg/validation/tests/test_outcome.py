import pytest
from conftest import (
    V1,
    Authority,
    LineageFixture,
    agent,
    policy,
    review_record,
    submission_record,
    workflow_activity,
)
from core import StaleVersionError, Version

from validation import (
    AppealGround,
    InvalidTransitionError,
    OutcomeStatus,
    ReviewVerdict,
    RevisionRef,
    ValidationAction,
    aggregate,
    file_appeal,
    reevaluate,
)


def aggregate_panel(lineage, submission, reviews, value="outcome", version=V1):
    coordinator = agent(lineage, f"aggregator-{value}")
    return aggregate(
        submission,
        reviews,
        policy(version),
        workflow_activity(
            lineage,
            ValidationAction.AGGREGATE,
            coordinator,
            value,
            version=version,
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def test_unanimous_panel_yields_only_procedural_support():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"reviewer-{index}"),
            ReviewVerdict.SUPPORTS,
            value=str(index),
        )
        for index in range(2)
    )
    outcome = aggregate_panel(lineage, submission, reviews)
    assert outcome.status is OutcomeStatus.PROCEDURALLY_SUPPORTED
    assert (outcome.support_count, outcome.reject_count, outcome.abstain_count) == (
        2,
        0,
        0,
    )
    assert outcome.reviews == reviews
    assert outcome.dissent == ()
    assert "truth" not in outcome.status.value


def test_disagreement_is_contested_not_majority_truth_and_preserves_all_reviews():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    verdicts = (
        ReviewVerdict.SUPPORTS,
        ReviewVerdict.SUPPORTS,
        ReviewVerdict.REJECTS,
    )
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"reviewer-{index}"),
            verdict,
            value=str(index),
        )
        for index, verdict in enumerate(verdicts)
    )
    outcome = aggregate_panel(lineage, submission, reviews)
    assert outcome.status is OutcomeStatus.CONTESTED
    assert outcome.support_count == 2
    assert outcome.reject_count == 1
    assert outcome.dissent == tuple(
        RevisionRef(review.id, review.version) for review in reviews
    )
    assert outcome.uncertainty is not None


@pytest.mark.parametrize(
    ("verdicts", "quorum"),
    [
        ((ReviewVerdict.SUPPORTS,), 2),
        ((ReviewVerdict.ABSTAIN, ReviewVerdict.ABSTAIN), 2),
    ],
)
def test_inadequate_or_all_abstaining_panels_abstain(verdicts, quorum):
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"reviewer-{index}"),
            verdict,
            value=str(index),
            confidence=None if verdict is ReviewVerdict.ABSTAIN else 0.7,
        )
        for index, verdict in enumerate(verdicts)
    )
    coordinator = agent(lineage, "aggregator")
    outcome = aggregate(
        submission,
        reviews,
        policy(quorum=quorum),
        workflow_activity(
            lineage, ValidationAction.AGGREGATE, coordinator, "abstention"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert outcome.status is OutcomeStatus.ABSTAIN
    assert outcome.uncertainty is not None


def test_duplicate_reviewer_cannot_be_counted_twice():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviewer = agent(lineage, "one-reviewer")
    first = review_record(
        lineage, submission, reviewer, ReviewVerdict.SUPPORTS, value="first"
    )
    second = review_record(
        lineage, submission, reviewer, ReviewVerdict.SUPPORTS, value="second"
    )
    coordinator = agent(lineage, "aggregator")
    with pytest.raises(InvalidTransitionError, match="more than once"):
        aggregate(
            submission,
            (first, second),
            policy(),
            workflow_activity(
                lineage, ValidationAction.AGGREGATE, coordinator, "duplicate"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_appeal_names_challenged_evidence_and_review():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"reviewer-{index}"),
            ReviewVerdict.REJECTS,
            value=str(index),
        )
        for index in range(2)
    )
    outcome = aggregate_panel(lineage, submission, reviews)
    appellant = submission.authors[0]
    appeal = file_appeal(
        outcome,
        appellant,
        AppealGround.BOTH,
        (RevisionRef(submission.evidence[0].id, submission.evidence[0].version),),
        (RevisionRef(reviews[0].id, reviews[0].version),),
        "The evidence interpretation and reviewer procedure are challenged.",
        workflow_activity(lineage, ValidationAction.APPEAL, appellant, "appeal"),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert appeal.outcome == RevisionRef(outcome.id, outcome.version)
    assert appeal.submission == RevisionRef(submission.id, submission.version)


def test_appeal_rejects_unknown_challenge_target():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"reviewer-{index}"),
            ReviewVerdict.REJECTS,
            value=str(index),
        )
        for index in range(2)
    )
    outcome = aggregate_panel(lineage, submission, reviews)
    appellant = submission.authors[0]
    with pytest.raises(InvalidTransitionError, match="outside"):
        file_appeal(
            outcome,
            appellant,
            AppealGround.PROCEDURE,
            (),
            (RevisionRef(outcome.id, outcome.version),),
            "Unknown review target.",
            workflow_activity(lineage, ValidationAction.APPEAL, appellant, "bad"),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_reevaluation_appends_new_outcome_with_fresh_reviewers():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    old_reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"old-{index}"),
            ReviewVerdict.REJECTS,
            value=f"old-{index}",
        )
        for index in range(2)
    )
    old_outcome = aggregate_panel(lineage, submission, old_reviews)
    appellant = submission.authors[0]
    appeal = file_appeal(
        old_outcome,
        appellant,
        AppealGround.PROCEDURE,
        (),
        (RevisionRef(old_reviews[0].id, old_reviews[0].version),),
        "Independent review procedure should be repeated.",
        workflow_activity(lineage, ValidationAction.APPEAL, appellant, "fresh"),
        authority=Authority(),
        provenance=lineage.store,
    )
    fresh_reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"fresh-{index}"),
            ReviewVerdict.SUPPORTS,
            value=f"fresh-{index}",
        )
        for index in range(2)
    )
    coordinator = agent(lineage, "reevaluator")
    v2 = Version(2)
    result = reevaluate(
        old_outcome,
        appeal,
        fresh_reviews,
        policy(v2),
        workflow_activity(
            lineage,
            ValidationAction.REEVALUATE,
            coordinator,
            "new-outcome",
            version=v2,
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert result.status is OutcomeStatus.PROCEDURALLY_SUPPORTED
    assert result.prior_outcome == RevisionRef(old_outcome.id, old_outcome.version)
    assert result.appeal == RevisionRef(appeal.id, appeal.version)
    assert old_outcome.status is OutcomeStatus.PROCEDURALLY_REJECTED


def test_reevaluation_rejects_reused_reviewer_and_stale_version():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    old_reviewer = agent(lineage, "old")
    old_reviews = (
        review_record(
            lineage, submission, old_reviewer, ReviewVerdict.REJECTS, value="old"
        ),
        review_record(
            lineage,
            submission,
            agent(lineage, "old-2"),
            ReviewVerdict.REJECTS,
            value="old-2",
        ),
    )
    old_outcome = aggregate_panel(lineage, submission, old_reviews)
    appellant = submission.authors[0]
    appeal = file_appeal(
        old_outcome,
        appellant,
        AppealGround.PROCEDURE,
        (),
        (RevisionRef(old_reviews[0].id, old_reviews[0].version),),
        "Repeat procedure.",
        workflow_activity(lineage, ValidationAction.APPEAL, appellant, "repeat"),
        authority=Authority(),
        provenance=lineage.store,
    )
    reused = (
        review_record(
            lineage, submission, old_reviewer, ReviewVerdict.SUPPORTS, value="reused"
        ),
    )
    coordinator = agent(lineage, "reevaluator")
    v2 = Version(2)
    with pytest.raises(InvalidTransitionError, match="fresh"):
        reevaluate(
            old_outcome,
            appeal,
            reused,
            policy(v2, quorum=1),
            workflow_activity(
                lineage,
                ValidationAction.REEVALUATE,
                coordinator,
                "reused",
                version=v2,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
    fresh = (
        review_record(
            lineage,
            submission,
            agent(lineage, "fresh"),
            ReviewVerdict.SUPPORTS,
            value="fresh",
        ),
    )
    with pytest.raises(StaleVersionError):
        reevaluate(
            old_outcome,
            appeal,
            fresh,
            policy(quorum=1),
            workflow_activity(
                lineage,
                ValidationAction.REEVALUATE,
                coordinator,
                "stale",
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
