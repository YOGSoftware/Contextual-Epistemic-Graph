import math

import pytest
from core import AdversarialInputError, MalformedInputError, Version

from conftest import (
    NOW,
    belief,
    claim,
    dependence,
    evidence,
    likelihood,
    probability_activity,
)
from probabilistic import (
    CalibrationSlice,
    Distribution,
    Forecast,
    UpdateStatus,
    calibration_report,
    update_belief,
)


def test_binary_bayes_update_preserves_context_revisions_and_provenance():
    item = evidence("e1")
    result = update_belief(
        belief(), (likelihood(item),), dependence((item,)), probability_activity()
    )
    assert result.status is UpdateStatus.UPDATED
    assert math.isclose(result.posterior.probability("true"), 0.8)
    assert result.evidence_revisions == ((item.id, item.version),)
    assert result.context == belief().context
    assert result.provenance == probability_activity().provenance


def test_dependent_evidence_abstains_instead_of_double_counting():
    left = evidence("left", source="shared")
    right = evidence("right", source="shared")
    result = update_belief(
        belief(),
        (likelihood(left), likelihood(right)),
        dependence((left, right)),
        probability_activity(),
    )
    assert result.status is UpdateStatus.UNDERSPECIFIED
    assert result.posterior is None
    assert "independence" in result.uncertainty


def test_duplicate_evidence_revision_is_adversarial():
    item = evidence("e1")
    with pytest.raises(AdversarialInputError):
        update_belief(
            belief(),
            (likelihood(item), likelihood(item)),
            dependence((item,)),
            probability_activity(),
        )


def test_dependence_must_cover_exact_versions():
    left, right = evidence("left"), evidence("right")
    with pytest.raises(MalformedInputError):
        update_belief(
            belief(), (likelihood(left),), dependence((right,)), probability_activity()
        )


def test_zero_probability_observation_abstains():
    item = evidence("e1")
    result = update_belief(
        belief(),
        (likelihood(item, 0.0, 0.0),),
        dependence((item,)),
        probability_activity(),
    )
    assert result.status is UpdateStatus.UNDERSPECIFIED
    assert "zero probability" in result.uncertainty


def test_distribution_requires_normalized_finite_probabilities():
    with pytest.raises(MalformedInputError):
        Distribution(("a", "b"), (0.2, 0.2))
    with pytest.raises(MalformedInputError):
        Distribution(("a", "b"), (float("nan"), float("nan")))


def test_calibration_reports_raw_overall_and_subgroup_metrics():
    forecasts = (
        Forecast(claim("a"), Version(1), 0.8, True, "group-a"),
        Forecast(claim("b"), Version(1), 0.2, False, "group-b"),
    )
    report = calibration_report(forecasts, probability_activity())
    assert math.isclose(report.brier_score, 0.04)
    assert report.mean_probability == 0.5
    assert report.observed_frequency == 0.5
    assert tuple(item.subgroup for item in report.slices) == ("group-a", "group-b")


def test_empty_calibration_is_explicit_abstention():
    report = calibration_report((), probability_activity())
    assert report.count == 0
    assert report.brier_score is None
    assert report.uncertainty


def test_update_activity_provenance_must_be_separate():
    item = evidence("e1")
    activity = probability_activity()
    bad = type(activity)(
        id=activity.id,
        version=activity.version,
        provenance=belief().provenance,
        timestamp=NOW,
        method=activity.method,
    )
    with pytest.raises(MalformedInputError):
        update_belief(belief(), (likelihood(item),), dependence((item,)), bad)


def test_likelihood_values_are_bound_into_result_identity():
    item = evidence("e1")
    assessed = dependence((item,))
    first = update_belief(
        belief(), (likelihood(item, 0.8, 0.2),), assessed, probability_activity()
    )
    second = update_belief(
        belief(), (likelihood(item, 0.7, 0.3),), assessed, probability_activity()
    )
    assert first.id != second.id


def test_calibration_slice_validates_public_metrics():
    with pytest.raises(MalformedInputError):
        CalibrationSlice("group", 0, 0.1, 0.5, 0.5)
    with pytest.raises(MalformedInputError):
        CalibrationSlice("group", 1, 2.0, 0.5, 0.5)
