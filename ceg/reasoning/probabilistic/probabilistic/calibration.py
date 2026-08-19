"""Raw Brier/calibration summaries over resolved binary forecasts."""

from __future__ import annotations

import hashlib

from core import Id, IdKind, MalformedInputError, ResourceLimitError

from .domain import (
    MAX_FORECASTS,
    CalibrationReport,
    CalibrationSlice,
    Forecast,
    ProbabilityActivity,
)


def _metrics(label: str, forecasts: tuple[Forecast, ...]) -> CalibrationSlice:
    count = len(forecasts)
    return CalibrationSlice(
        subgroup=label,
        count=count,
        brier_score=sum(
            (item.probability - float(item.outcome)) ** 2 for item in forecasts
        )
        / count,
        mean_probability=sum(item.probability for item in forecasts) / count,
        observed_frequency=sum(float(item.outcome) for item in forecasts) / count,
    )


def calibration_report(
    forecasts: tuple[Forecast, ...],
    activity: ProbabilityActivity,
) -> CalibrationReport:
    """Report raw calibration metrics; never label a forecaster truthful."""

    if not isinstance(forecasts, tuple) or not all(
        isinstance(item, Forecast) for item in forecasts
    ):
        raise MalformedInputError("forecasts must be a tuple of Forecast")
    if len(forecasts) > MAX_FORECASTS:
        raise ResourceLimitError(f"calibration exceeds {MAX_FORECASTS} forecasts")
    if not isinstance(activity, ProbabilityActivity):
        raise MalformedInputError("activity must be a ProbabilityActivity")
    digest = hashlib.sha256(
        repr((activity.id, activity.version, forecasts)).encode()
    ).hexdigest()
    result_id = Id(IdKind.RESULT, f"calibration:{digest}")

    def make(
        brier_score: float | None,
        mean_probability: float | None,
        observed_frequency: float | None,
        slices: tuple[CalibrationSlice, ...],
        uncertainty: str | None = None,
    ) -> CalibrationReport:
        return CalibrationReport(
            id=result_id,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            forecasts=forecasts,
            count=len(forecasts),
            brier_score=brier_score,
            mean_probability=mean_probability,
            observed_frequency=observed_frequency,
            slices=slices,
            activity=activity.id,
            method=activity.method,
            uncertainty=uncertainty,
        )

    if not forecasts:
        return make(
            None,
            None,
            None,
            (),
            "no resolved forecasts were supplied",
        )
    overall = _metrics("all", forecasts)
    labels = tuple(sorted({item.subgroup for item in forecasts}))
    slices = tuple(
        _metrics(label, tuple(item for item in forecasts if item.subgroup == label))
        for label in labels
    )
    return make(
        overall.brier_score,
        overall.mean_probability,
        overall.observed_frequency,
        slices,
    )
