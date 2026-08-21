"""Aggregate classification, abstention, revisions, and adversarial cases."""

from dataclasses import replace

import pytest
from conftest import activity, candidate, context_record, dimension, prov
from core import (
    AdversarialInputError,
    MalformedInputError,
    MissingProvenanceError,
    ResourceLimitError,
    Version,
)

from novelty import NoveltyClass, assess_novelty


def _scope(name: str):
    return context_record(name, dimension("place", "A"))


def test_assessment_duplicate():
    result = assess_novelty(
        candidate("new", "same", _scope("new-scope")),
        (candidate("prior", "SAME", _scope("prior-scope")),),
        activity(),
    )
    assert result.classification is NoveltyClass.DUPLICATE
    assert result.uncertainty is None


def test_assessment_refinement():
    broad = context_record("broad", dimension("drug", "works"))
    narrow = context_record(
        "narrow", dimension("drug", "works"), dimension("population", "adults")
    )
    result = assess_novelty(
        candidate("new", "drug works", narrow),
        (candidate("prior", "drug works", broad),),
        activity(),
    )
    assert result.classification is NoveltyClass.REFINEMENT


def test_assessment_context_mismatch():
    left = context_record("left", dimension("frame", "A", defined=True))
    right = context_record("right", dimension("frame", "B", defined=True))
    result = assess_novelty(
        candidate("new", context=left),
        (candidate("prior", context=right),),
        activity(),
    )
    assert result.classification is NoveltyClass.CONTEXT_MISMATCH


def test_no_priors_abstains_instead_of_claiming_vacuous_novelty():
    result = assess_novelty(candidate("new"), (), activity())
    assert result.classification is NoveltyClass.ABSTAIN
    assert result.uncertainty is not None
    assert "no prior claims" in result.uncertainty.reason


def test_semantic_paraphrase_abstains():
    result = assess_novelty(
        candidate("new", "lion inhabits Africa", _scope("new-scope")),
        (candidate("prior", "African habitat includes lions", _scope("prior-scope")),),
        activity(),
    )
    assert result.classification is NoveltyClass.ABSTAIN
    assert result.uncertainty is not None


def test_conflicting_refinement_and_context_mismatch_abstains():
    narrow = context_record(
        "narrow",
        dimension("frame", "A", defined=True),
        dimension("population", "adults"),
    )
    broad = context_record("broad", dimension("frame", "A", defined=True))
    mismatch = context_record("mismatch", dimension("frame", "B", defined=True))
    result = assess_novelty(
        candidate("new", context=narrow),
        (
            candidate("broad-prior", context=broad),
            candidate("mismatch-prior", context=mismatch),
        ),
        activity(),
    )
    assert result.classification is NoveltyClass.ABSTAIN
    assert "conflicting" in result.uncertainty.reason  # type: ignore[union-attr]


def test_duplicate_is_decisive_even_with_unresolved_prior():
    scope = _scope("scope")
    result = assess_novelty(
        candidate("new", "same", scope),
        (
            candidate("exact", "same", _scope("exact-scope")),
            candidate("unknown", "different", _scope("unknown-scope")),
        ),
        activity(),
    )
    assert result.classification is NoveltyClass.DUPLICATE


def test_assessment_preserves_ordered_prior_revisions_and_activity_envelope():
    new = candidate("new", claim_version=Version(3))
    first = candidate("p1", claim_version=Version(4))
    second = candidate("p2", claim_version=Version(6))
    novelty_activity = activity(version=Version(2))
    result = assess_novelty(new, (first, second), novelty_activity)

    assert result.candidate_version == Version(3)
    assert result.priors == (first.id, second.id)
    assert result.prior_versions == (Version(4), Version(6))
    assert all(item.activity == novelty_activity.id for item in result.comparisons)
    assert all(
        item.provenance == novelty_activity.provenance for item in result.comparisons
    )


def test_assessment_is_deterministic_and_order_is_auditable():
    new = candidate("new")
    first = candidate("p1")
    second = candidate("p2")
    novelty_activity = activity()
    result = assess_novelty(new, (first, second), novelty_activity)
    assert result == assess_novelty(new, (first, second), novelty_activity)
    assert result.id != assess_novelty(new, (second, first), novelty_activity).id


def test_duplicate_prior_revision_is_adversarial():
    prior = candidate("prior")
    with pytest.raises(AdversarialInputError, match="duplicate prior"):
        assess_novelty(candidate("new"), (prior, prior), activity())


def test_candidate_replay_as_prior_is_adversarial():
    new = candidate("new")
    with pytest.raises(AdversarialInputError, match="replayed"):
        assess_novelty(new, (new,), activity())


def test_multiple_prior_revisions_require_explicit_stale_policy():
    first = candidate("prior", claim_version=Version(1))
    second = candidate("prior", claim_version=Version(2))
    with pytest.raises(AdversarialInputError, match="stale-version"):
        assess_novelty(candidate("new"), (first, second), activity())


def test_resource_limit_checked_before_pairwise_work():
    prior = candidate("prior")
    with pytest.raises(ResourceLimitError, match="1000"):
        assess_novelty(candidate("new"), (prior,) * 1001, activity())


@pytest.mark.parametrize("position", ["candidate", "priors", "activity"])
def test_assessment_rejects_wrong_argument_types(position):
    values = {"candidate": candidate("new"), "priors": (), "activity": activity()}
    values[position] = "invalid"
    with pytest.raises(MalformedInputError):
        assess_novelty(values["candidate"], values["priors"], values["activity"])  # type: ignore[arg-type]


def test_assessment_rejects_shared_activity_provenance():
    shared = prov("shared")
    with pytest.raises(MalformedInputError, match="distinct"):
        assess_novelty(
            candidate("new", provenance=shared), (), activity(provenance=shared)
        )


def test_assessment_rejects_activity_provenance_shared_with_context():
    new = candidate("new")
    with pytest.raises(MalformedInputError, match="distinct"):
        assess_novelty(new, (), activity(provenance=new.context.provenance))


def test_activity_rejects_reused_inner_context_provenance():
    shared = prov("shared-activity")
    with pytest.raises(MalformedInputError, match="distinct provenance"):
        activity(provenance=shared, context_provenance=shared)


def test_activity_requires_inner_context_provenance():
    with pytest.raises(MissingProvenanceError, match="context comparison"):
        replace(activity(), context_provenance=None)  # type: ignore[arg-type]


def test_manual_assessment_cannot_change_classification():
    result = assess_novelty(candidate("new"), (), activity())
    with pytest.raises(MalformedInputError, match="derived"):
        replace(result, classification=NoveltyClass.NOVEL_CLAIM)


def test_manual_abstention_cannot_erase_uncertainty():
    result = assess_novelty(candidate("new"), (), activity())
    with pytest.raises(MalformedInputError, match="explicit uncertainty"):
        replace(result, uncertainty=None)


def test_manual_assessment_cannot_drop_prior_revision():
    result = assess_novelty(candidate("new"), (candidate("prior"),), activity())
    with pytest.raises(MalformedInputError, match="align"):
        replace(result, prior_versions=())


def test_manual_assessment_cannot_swap_activity():
    result = assess_novelty(candidate("new"), (candidate("prior"),), activity())
    with pytest.raises(MalformedInputError, match="activity envelope"):
        replace(result, activity=activity("other").id)


def test_baseline_never_emits_novel_claim_without_semantic_evidence():
    cases = (
        (),
        (candidate("p1", "different"),),
        (candidate("p2", "semantic paraphrase"),),
    )
    for priors in cases:
        assert (
            assess_novelty(
                candidate("new", "candidate text"), priors, activity()
            ).classification
            is not NoveltyClass.NOVEL_CLAIM
        )
