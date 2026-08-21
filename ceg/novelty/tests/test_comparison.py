"""Pairwise exact/context baseline, preservation, and failure behavior."""

from dataclasses import replace

import pytest
from conftest import activity, candidate, context_record, dimension, prov
from context import ContextRelation
from core import IdKind, MalformedInputError, Version

from novelty import ComparisonRelation, compare


def _same_scope(name: str):
    return context_record(name, dimension("place", "A"))


def test_exact_duplicate_normalizes_case_and_whitespace():
    result = compare(
        candidate("new", "  LION   inhabits Africa ", _same_scope("new-scope")),
        candidate("prior", "lion inhabits africa", _same_scope("prior-scope")),
        activity(),
    )
    assert result.relation is ComparisonRelation.DUPLICATE
    assert result.context_relation is ContextRelation.COMPATIBLE


def test_context_refinement_requires_same_exact_proposition():
    broad = context_record("broad", dimension("drug", "works"))
    narrow = context_record(
        "narrow", dimension("drug", "works"), dimension("population", "adults")
    )
    result = compare(
        candidate("new", "drug works", narrow),
        candidate("prior", "drug works", broad),
        activity(),
    )
    assert result.relation is ComparisonRelation.REFINEMENT
    assert result.refinement == narrow.id


def test_broadening_is_not_guessed_as_novel_or_refinement():
    broad = context_record("broad", dimension("drug", "works"))
    narrow = context_record(
        "narrow", dimension("drug", "works"), dimension("population", "adults")
    )
    result = compare(
        candidate("new", "drug works", broad),
        candidate("prior", "drug works", narrow),
        activity(),
    )
    assert result.relation is ComparisonRelation.UNDERSPECIFIED
    assert result.uncertainty is not None


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("lion inhabits Africa", "African habitat includes lions"),
        ("candidate theorem", "different prior proposition"),
    ],
)
def test_text_inequality_abstains_instead_of_guessing_semantic_novelty(left, right):
    result = compare(
        candidate("new", left, _same_scope("new-scope")),
        candidate("prior", right, _same_scope("prior-scope")),
        activity(),
    )
    assert result.relation is ComparisonRelation.UNDERSPECIFIED
    assert result.uncertainty is not None


def test_apparent_contradiction_in_different_frames_is_context_mismatch():
    geocentric = context_record("geo", dimension("frame", "geocentric", defined=True))
    heliocentric = context_record(
        "helio", dimension("frame", "heliocentric", defined=True)
    )
    result = compare(
        candidate("new", "body A orbits body B", geocentric),
        candidate("prior", "body A orbits body B", heliocentric),
        activity(),
    )
    assert result.relation is ComparisonRelation.CONTEXT_MISMATCH
    assert result.context_relation is ContextRelation.CONTEXT_MISMATCH


def test_empty_context_abstains():
    result = compare(
        candidate("new", context=context_record("empty")),
        candidate("prior", context=_same_scope("prior-scope")),
        activity(),
    )
    assert result.relation is ComparisonRelation.UNDERSPECIFIED


def test_comparison_preserves_claim_and_context_revisions_and_provenance():
    candidate_context = replace(_same_scope("new-scope"), version=Version(4))
    prior_context = replace(_same_scope("prior-scope"), version=Version(7))
    new = candidate("new", context=candidate_context, claim_version=Version(3))
    prior = candidate("prior", context=prior_context, claim_version=Version(5))
    novelty_activity = activity(version=Version(2))

    result = compare(new, prior, novelty_activity)

    assert (result.candidate, result.candidate_version) == (new.id, Version(3))
    assert (result.prior, result.prior_version) == (prior.id, Version(5))
    assert (result.candidate_context, result.candidate_context_version) == (
        candidate_context.id,
        Version(4),
    )
    assert (result.prior_context, result.prior_context_version) == (
        prior_context.id,
        Version(7),
    )
    assert result.context_comparison.left_version == Version(4)
    assert result.context_comparison.right_version == Version(7)
    assert result.provenance == novelty_activity.provenance
    assert result.context_comparison.provenance == novelty_activity.context_provenance
    assert result.context_comparison.provenance != result.provenance
    assert result.context_comparison.activity != result.activity


def test_comparison_is_deterministic_and_binds_input_revisions():
    new = candidate("new", context=_same_scope("new-scope"))
    prior = candidate("prior", context=_same_scope("prior-scope"))
    novelty_activity = activity()
    first = compare(new, prior, novelty_activity)
    assert first == compare(new, prior, novelty_activity)
    revised = compare(replace(new, claim_version=Version(2)), prior, novelty_activity)
    assert first.id != revised.id


def test_derived_identity_is_bounded_for_long_input_ids():
    new = candidate("n" * 900, context=_same_scope("new-scope"))
    prior = candidate("p" * 900, context=_same_scope("prior-scope"))
    result = compare(new, prior, activity("a" * 900))
    assert result.id.kind is IdKind.RESULT
    assert len(result.id.value) <= 1024


@pytest.mark.parametrize("position", ["candidate", "prior", "activity"])
def test_compare_rejects_wrong_argument_types(position):
    values = {
        "candidate": candidate("new"),
        "prior": candidate("prior"),
        "activity": activity(),
    }
    values[position] = "invalid"
    with pytest.raises(MalformedInputError):
        compare(values["candidate"], values["prior"], values["activity"])  # type: ignore[arg-type]


def test_compare_rejects_shared_activity_provenance():
    shared = prov("shared")
    with pytest.raises(MalformedInputError, match="distinct"):
        compare(
            candidate("new", provenance=shared),
            candidate("prior"),
            activity(provenance=shared),
        )


def test_compare_rejects_activity_provenance_shared_with_context():
    new = candidate("new")
    with pytest.raises(MalformedInputError, match="all input provenance"):
        compare(
            new,
            candidate("prior"),
            activity(provenance=new.context.provenance),
        )


def test_compare_rejects_context_activity_provenance_shared_with_input():
    new = candidate("new")
    with pytest.raises(MalformedInputError, match="all input provenance"):
        compare(
            new,
            candidate("prior"),
            activity(context_provenance=new.context.provenance),
        )


def test_manual_comparison_cannot_drift_context_relation():
    result = compare(candidate("new"), candidate("prior"), activity())
    with pytest.raises(MalformedInputError, match="context_relation"):
        replace(result, context_relation=ContextRelation.CONTEXT_MISMATCH)


def test_manual_comparison_cannot_drift_context_revision():
    result = compare(candidate("new"), candidate("prior"), activity())
    with pytest.raises(MalformedInputError, match="context revisions"):
        replace(result, candidate_context_version=Version(99))


def test_manual_refinement_cannot_reverse_narrower_context():
    broad = context_record("broad", dimension("drug", "works"))
    narrow = context_record(
        "narrow", dimension("drug", "works"), dimension("population", "adults")
    )
    result = compare(
        candidate("new", "drug works", broad),
        candidate("prior", "drug works", narrow),
        activity(),
    )
    with pytest.raises(MalformedInputError, match="candidate context"):
        replace(result, relation=ComparisonRelation.REFINEMENT)


def test_manual_comparison_cannot_reuse_context_activity():
    result = compare(candidate("new"), candidate("prior"), activity())
    forged = replace(result.context_comparison, activity=result.activity)
    with pytest.raises(MalformedInputError, match="distinct activities"):
        replace(result, context_comparison=forged)


def test_comparison_method_rejects_control_text():
    result = compare(candidate("new"), candidate("prior"), activity())
    with pytest.raises(MalformedInputError, match="control"):
        replace(result, method="unsafe\nmethod")
