from __future__ import annotations

from dataclasses import replace

import pytest
from core import (
    AdversarialInputError,
    AmbiguityError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    UnsupportedSemanticsError,
    Version,
)
from validation import ReviewVerdict, RevisionRef

from reputation import (
    AppealState,
    AuthorizationError,
    DecayPolicy,
    EstimateReason,
    EstimateStatus,
    EventSignal,
    ReputationAction,
    build_profile,
    estimate_reliability,
    record_event,
)

from .builders import (
    DOMAIN,
    Authority,
    Lineage,
    agent,
    outcome_with_reviews,
    reputation_activity,
)

V1 = Version(1)


def _event(
    lineage: Lineage,
    verdicts: tuple[ReviewVerdict, ...] = (
        ReviewVerdict.SUPPORTS,
        ReviewVerdict.SUPPORTS,
    ),
    *,
    review_index: int = 0,
    value: str = "event",
):
    outcome, reviews = outcome_with_reviews(lineage, verdicts)
    coordinator = agent(lineage, "reputation-coordinator")
    event = record_event(
        outcome,
        reviews[review_index],
        DOMAIN,
        V1,
        reputation_activity(lineage, ReputationAction.RECORD_EVENT, coordinator, value),
        authority=Authority(),
        provenance=lineage.store,
    )
    return event, outcome, reviews, coordinator


def test_records_exact_procedural_event_without_truth_claim(lineage: Lineage) -> None:
    event, outcome, reviews, _ = _event(lineage)

    assert event.outcome is outcome
    assert event.review is reviews[0]
    assert event.subject == reviews[0].reviewer
    assert event.domain == DOMAIN
    assert event.domain_version == V1
    assert event.signal is EventSignal.PROCEDURALLY_ALIGNED
    assert event.uncertainty is not None
    assert reviews[0].rationale not in repr(event)


def test_contested_and_abstaining_reviews_remain_visible(lineage: Lineage) -> None:
    outcome, reviews = outcome_with_reviews(
        lineage,
        (
            ReviewVerdict.SUPPORTS,
            ReviewVerdict.REJECTS,
            ReviewVerdict.ABSTAIN,
        ),
    )
    coordinator = agent(lineage, "reputation-coordinator")
    events = tuple(
        record_event(
            outcome,
            review,
            DOMAIN,
            V1,
            reputation_activity(
                lineage,
                ReputationAction.RECORD_EVENT,
                coordinator,
                f"event-{index}",
                offset_seconds=index,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        for index, review in enumerate(reviews)
    )

    assert tuple(item.signal for item in events) == (
        EventSignal.UNRESOLVED,
        EventSignal.UNRESOLVED,
        EventSignal.JUSTIFIED_ABSTENTION,
    )
    profile = build_profile(
        reviews[0].reviewer,
        DOMAIN,
        V1,
        (events[0],),
        reputation_activity(
            lineage, ReputationAction.BUILD_PROFILE, coordinator, "profile"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert (
        profile.aligned_count,
        profile.abstention_count,
        profile.unresolved_count,
    ) == (
        0,
        0,
        1,
    )


def test_profile_is_domain_and_revision_local(lineage: Lineage) -> None:
    event, _, _, coordinator = _event(lineage)
    profile = build_profile(
        event.subject,
        DOMAIN,
        V1,
        (event,),
        reputation_activity(
            lineage, ReputationAction.BUILD_PROFILE, coordinator, "profile"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )

    assert profile.events == (event,)
    assert profile.aligned_count == 1
    assert profile.observation_start == event.timestamp
    assert profile.observation_end == event.timestamp
    assert profile.decay is DecayPolicy.NONE

    other_domain = Id(IdKind.ONTOLOGY_TERM, "other-domain")
    with pytest.raises(AmbiguityError, match="cannot cross"):
        build_profile(
            event.subject,
            other_domain,
            V1,
            (event,),
            reputation_activity(
                lineage, ReputationAction.BUILD_PROFILE, coordinator, "wrong-domain"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_profile_rejects_replay_double_counting(lineage: Lineage) -> None:
    event, _, _, coordinator = _event(lineage)
    with pytest.raises(AdversarialInputError, match="double-counted"):
        build_profile(
            event.subject,
            DOMAIN,
            V1,
            (event, event),
            reputation_activity(
                lineage, ReputationAction.BUILD_PROFILE, coordinator, "replay"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_profile_bounds_untrusted_event_collections(lineage: Lineage) -> None:
    event, _, _, coordinator = _event(lineage)
    with pytest.raises(ResourceLimitError, match="10000"):
        build_profile(
            event.subject,
            DOMAIN,
            V1,
            (event,) * 10_001,
            reputation_activity(
                lineage, ReputationAction.BUILD_PROFILE, coordinator, "oversized"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_estimate_abstains_without_independent_resolution(lineage: Lineage) -> None:
    event, _, _, coordinator = _event(lineage)
    profile = build_profile(
        event.subject,
        DOMAIN,
        V1,
        (event,),
        reputation_activity(
            lineage, ReputationAction.BUILD_PROFILE, coordinator, "profile"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    estimate = estimate_reliability(
        profile,
        reputation_activity(
            lineage, ReputationAction.ESTIMATE, coordinator, "estimate"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )

    assert estimate.status is EstimateStatus.ABSTAIN
    assert estimate.reason is EstimateReason.NO_INDEPENDENT_RESOLUTION
    assert estimate.value is None
    assert estimate.interval_low is None
    assert estimate.interval_high is None
    assert estimate.informative_events == 0
    assert estimate.total_events == 1


def test_empty_profile_abstains_as_no_events(lineage: Lineage) -> None:
    subject = agent(lineage, "empty-subject")
    coordinator = agent(lineage, "reputation-coordinator")
    profile = build_profile(
        subject,
        DOMAIN,
        V1,
        (),
        reputation_activity(
            lineage, ReputationAction.BUILD_PROFILE, coordinator, "empty-profile"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    estimate = estimate_reliability(
        profile,
        reputation_activity(
            lineage, ReputationAction.ESTIMATE, coordinator, "empty-estimate"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert estimate.reason is EstimateReason.NO_EVENTS
    assert estimate.total_events == 0


def test_confidence_and_credentials_never_weight_signal(lineage: Lineage) -> None:
    outcome, reviews = outcome_with_reviews(
        lineage,
        (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
        confidences=(0.01, 1.0),
    )
    coordinator = agent(lineage, "reputation-coordinator")
    signals = tuple(
        record_event(
            outcome,
            review,
            DOMAIN,
            V1,
            reputation_activity(
                lineage, ReputationAction.RECORD_EVENT, coordinator, f"confidence-{i}"
            ),
            authority=Authority(),
            provenance=lineage.store,
        ).signal
        for i, review in enumerate(reviews)
    )
    assert signals == (
        EventSignal.PROCEDURALLY_ALIGNED,
        EventSignal.PROCEDURALLY_ALIGNED,
    )


def test_exact_review_membership_and_domain_are_enforced(lineage: Lineage) -> None:
    outcome_a, reviews_a = outcome_with_reviews(lineage, (ReviewVerdict.SUPPORTS,) * 2)
    outcome_b, _ = outcome_with_reviews(lineage, (ReviewVerdict.REJECTS,) * 2)
    coordinator = agent(lineage, "reputation-coordinator")
    activity = reputation_activity(
        lineage, ReputationAction.RECORD_EVENT, coordinator, "mismatch"
    )
    with pytest.raises(AmbiguityError, match="exact member"):
        record_event(
            outcome_b,
            reviews_a[0],
            DOMAIN,
            V1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(AmbiguityError, match="does not declare"):
        record_event(
            outcome_a,
            reviews_a[0],
            Id(IdKind.ONTOLOGY_TERM, "undeclared-domain"),
            V1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(AmbiguityError, match="candidate context"):
        record_event(
            outcome_a,
            reviews_a[0],
            DOMAIN,
            Version(2),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
    with pytest.raises(UnsupportedSemanticsError, match="ontology term"):
        record_event(
            outcome_a,
            reviews_a[0],
            Id(IdKind.ONTOLOGY_CLASS, "domain-class"),
            V1,
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )


def test_appeal_re_evaluation_state_is_preserved(lineage: Lineage) -> None:
    event, outcome, reviews, coordinator = _event(lineage)
    reevaluated = replace(
        outcome,
        id=Id(IdKind.DECISION, "reevaluated-outcome"),
        prior_outcome=RevisionRef(outcome.id, outcome.version),
        appeal=RevisionRef(Id(IdKind.PROPOSAL, "appeal"), V1),
    )
    reevaluated_event = record_event(
        reevaluated,
        reviews[0],
        DOMAIN,
        V1,
        reputation_activity(
            lineage, ReputationAction.RECORD_EVENT, coordinator, "reevaluated"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    assert event.appeal_state is AppealState.NO_REEVALUATION_RECORDED
    assert reevaluated_event.appeal_state is AppealState.REEVALUATED
    assert reevaluated_event.outcome.prior_outcome == RevisionRef(outcome.id, V1)


def test_authorization_and_activity_action_are_enforced(lineage: Lineage) -> None:
    outcome, reviews = outcome_with_reviews(lineage, (ReviewVerdict.SUPPORTS,) * 2)
    coordinator = agent(lineage, "reputation-coordinator")
    activity = reputation_activity(
        lineage, ReputationAction.RECORD_EVENT, coordinator, "denied"
    )
    with pytest.raises(AuthorizationError):
        record_event(
            outcome,
            reviews[0],
            DOMAIN,
            V1,
            activity,
            authority=Authority(allow=False),
            provenance=lineage.store,
        )
    with pytest.raises(MalformedInputError, match="matching"):
        record_event(
            outcome,
            reviews[0],
            DOMAIN,
            V1,
            reputation_activity(
                lineage, ReputationAction.ESTIMATE, coordinator, "wrong-action"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )


def test_missing_provenance_and_fabricated_agent_fail(lineage: Lineage) -> None:
    outcome, reviews = outcome_with_reviews(lineage, (ReviewVerdict.SUPPORTS,) * 2)
    coordinator = agent(lineage, "reputation-coordinator")
    activity = reputation_activity(
        lineage, ReputationAction.RECORD_EVENT, coordinator, "missing"
    )
    empty = Lineage.create()
    with pytest.raises(MissingProvenanceError):
        record_event(
            outcome,
            reviews[0],
            DOMAIN,
            V1,
            activity,
            authority=Authority(),
            provenance=empty.store,
        )

    fabricated = replace(reviews[0].reviewer, label="fabricated-label")
    fabricated_review = replace(
        reviews[0],
        reviewer=fabricated,
        assignment=replace(reviews[0].assignment, reviewer=fabricated),
    )
    fabricated_outcome = replace(
        outcome,
        reviews=(fabricated_review, reviews[1]),
    )
    with pytest.raises(MalformedInputError, match="does not match lineage"):
        record_event(
            fabricated_outcome,
            fabricated_review,
            DOMAIN,
            V1,
            reputation_activity(
                lineage, ReputationAction.RECORD_EVENT, coordinator, "fabricated"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
