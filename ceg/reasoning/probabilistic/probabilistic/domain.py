"""Domain contracts for bounded probabilistic reasoning and calibration."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

from context import Context
from core import Id, IdKind, MalformedInputError, ResourceLimitError, Version
from evidence import Evidence
from models import Model

from .object import ProbabilisticObject

MAX_OUTCOMES = 1_024
MAX_EVIDENCE = 1_024
MAX_FORECASTS = 100_000
MAX_LABEL_LENGTH = 256


def _probability(value: object, owner: str) -> None:
    if (
        not isinstance(value, float)
        or not math.isfinite(value)
        or not 0.0 <= value <= 1.0
    ):
        raise MalformedInputError(f"{owner} must be a finite float in [0, 1]")


@dataclass(frozen=True)
class Distribution:
    outcomes: tuple[str, ...]
    probabilities: tuple[float, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.outcomes, tuple)
            or not self.outcomes
            or not all(isinstance(item, str) and item for item in self.outcomes)
        ):
            raise MalformedInputError("Distribution.outcomes must be non-empty strings")
        if len(self.outcomes) > MAX_OUTCOMES:
            raise ResourceLimitError(f"Distribution exceeds {MAX_OUTCOMES} outcomes")
        if len(set(self.outcomes)) != len(self.outcomes):
            raise MalformedInputError("Distribution outcomes must be unique")
        if not isinstance(self.probabilities, tuple) or len(self.probabilities) != len(
            self.outcomes
        ):
            raise MalformedInputError(
                "Distribution probabilities must align with outcomes"
            )
        for value in self.probabilities:
            _probability(value, "Distribution probability")
        if not math.isclose(sum(self.probabilities), 1.0, rel_tol=0.0, abs_tol=1e-12):
            raise MalformedInputError("Distribution probabilities must sum to 1")

    def probability(self, outcome: str) -> float:
        try:
            return self.probabilities[self.outcomes.index(outcome)]
        except ValueError as exc:
            raise MalformedInputError(
                f"unknown distribution outcome {outcome!r}"
            ) from exc


@dataclass(frozen=True, kw_only=True)
class BeliefModel(ProbabilisticObject):
    target: Id
    target_version: Version
    context: Context
    model: Model
    prior: Distribution

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.MODEL:
            raise MalformedInputError("BeliefModel.id must be a MODEL-kind Id")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("BeliefModel.target must be a CLAIM-kind Id")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("BeliefModel.target_version must be a Version")
        if not isinstance(self.context, Context):
            raise MalformedInputError("BeliefModel.context must be a Context")
        if not isinstance(self.model, Model):
            raise MalformedInputError("BeliefModel.model must be a Model")
        if not isinstance(self.prior, Distribution) or self.prior.outcomes != (
            "true",
            "false",
        ):
            raise MalformedInputError(
                "BeliefModel.prior must be a binary ('true', 'false') Distribution"
            )


@dataclass(frozen=True)
class EvidenceLikelihood:
    evidence: Evidence
    if_true: float
    if_false: float

    def __post_init__(self) -> None:
        if not isinstance(self.evidence, Evidence):
            raise MalformedInputError("EvidenceLikelihood.evidence must be Evidence")
        _probability(self.if_true, "EvidenceLikelihood.if_true")
        _probability(self.if_false, "EvidenceLikelihood.if_false")


@dataclass(frozen=True, kw_only=True)
class ProbabilityActivity(ProbabilisticObject):
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("ProbabilityActivity.id must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("ProbabilityActivity.method must be non-empty")
        if len(self.method) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(
                f"ProbabilityActivity.method exceeds {MAX_LABEL_LENGTH}"
            )


class UpdateStatus(Enum):
    UPDATED = "updated"
    UNDERSPECIFIED = "underspecified"


@dataclass(frozen=True, kw_only=True)
class UpdateResult(ProbabilisticObject):
    target: Id
    target_version: Version
    belief_model: Id
    belief_model_version: Version
    context: Context
    model_revision: tuple[Id, Version]
    prior: Distribution
    posterior: Distribution | None
    evidence_revisions: tuple[tuple[Id, Version], ...]
    dependence: tuple[Id, Version]
    status: UpdateStatus
    activity: Id
    method: str
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("UpdateResult.id must be RESULT-kind")
        if not isinstance(self.target, Id) or self.target.kind is not IdKind.CLAIM:
            raise MalformedInputError("UpdateResult.target must be CLAIM-kind")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("UpdateResult.target_version must be Version")
        if (
            not isinstance(self.belief_model, Id)
            or self.belief_model.kind is not IdKind.MODEL
        ):
            raise MalformedInputError("UpdateResult.belief_model must be MODEL-kind")
        if not isinstance(self.belief_model_version, Version):
            raise MalformedInputError(
                "UpdateResult.belief_model_version must be Version"
            )
        if not isinstance(self.context, Context):
            raise MalformedInputError("UpdateResult.context must be Context")
        if (
            not isinstance(self.model_revision, tuple)
            or len(self.model_revision) != 2
            or not isinstance(self.model_revision[0], Id)
            or self.model_revision[0].kind is not IdKind.MODEL
            or not isinstance(self.model_revision[1], Version)
        ):
            raise MalformedInputError("UpdateResult.model_revision is malformed")
        if not isinstance(self.prior, Distribution):
            raise MalformedInputError("UpdateResult.prior must be Distribution")
        if self.posterior is not None and not isinstance(self.posterior, Distribution):
            raise MalformedInputError(
                "UpdateResult.posterior must be Distribution or None"
            )
        if not isinstance(self.evidence_revisions, tuple) or not all(
            isinstance(item, tuple)
            and len(item) == 2
            and isinstance(item[0], Id)
            and item[0].kind is IdKind.EVIDENCE
            and isinstance(item[1], Version)
            for item in self.evidence_revisions
        ):
            raise MalformedInputError("UpdateResult.evidence_revisions is malformed")
        if len(set(self.evidence_revisions)) != len(self.evidence_revisions):
            raise MalformedInputError("UpdateResult evidence revisions must be unique")
        if (
            not isinstance(self.dependence, tuple)
            or len(self.dependence) != 2
            or not isinstance(self.dependence[0], Id)
            or self.dependence[0].kind is not IdKind.RESULT
            or not isinstance(self.dependence[1], Version)
        ):
            raise MalformedInputError("UpdateResult.dependence is malformed")
        if not isinstance(self.status, UpdateStatus):
            raise MalformedInputError("UpdateResult.status must be UpdateStatus")
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError("UpdateResult.activity must be ACTIVITY-kind")
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("UpdateResult.method must be non-empty")
        if self.status is UpdateStatus.UPDATED and self.posterior is None:
            raise MalformedInputError("UPDATED requires a posterior")
        if self.status is UpdateStatus.UPDATED and self.uncertainty is not None:
            raise MalformedInputError("UPDATED cannot carry abstention uncertainty")
        if self.posterior is not None and self.posterior.outcomes != ("true", "false"):
            raise MalformedInputError(
                "UpdateResult.posterior must be binary true/false"
            )
        if self.status is UpdateStatus.UNDERSPECIFIED and (
            self.posterior is not None or not self.uncertainty
        ):
            raise MalformedInputError("UNDERSPECIFIED requires only uncertainty")


@dataclass(frozen=True)
class Forecast:
    target: Id
    target_version: Version
    probability: float
    outcome: bool
    subgroup: str = "all"

    def __post_init__(self) -> None:
        if not isinstance(self.target, Id):
            raise MalformedInputError("Forecast.target must be an Id")
        if not isinstance(self.target_version, Version):
            raise MalformedInputError("Forecast.target_version must be a Version")
        _probability(self.probability, "Forecast.probability")
        if not isinstance(self.outcome, bool):
            raise MalformedInputError("Forecast.outcome must be bool")
        if not isinstance(self.subgroup, str) or not self.subgroup:
            raise MalformedInputError("Forecast.subgroup must be non-empty")
        if len(self.subgroup) > MAX_LABEL_LENGTH:
            raise ResourceLimitError(f"Forecast.subgroup exceeds {MAX_LABEL_LENGTH}")


@dataclass(frozen=True)
class CalibrationSlice:
    subgroup: str
    count: int
    brier_score: float
    mean_probability: float
    observed_frequency: float

    def __post_init__(self) -> None:
        if not isinstance(self.subgroup, str) or not self.subgroup:
            raise MalformedInputError("CalibrationSlice.subgroup must be non-empty")
        if (
            isinstance(self.count, bool)
            or not isinstance(self.count, int)
            or self.count < 1
        ):
            raise MalformedInputError(
                "CalibrationSlice.count must be a positive integer"
            )
        for name in ("brier_score", "mean_probability", "observed_frequency"):
            _probability(getattr(self, name), f"CalibrationSlice.{name}")


@dataclass(frozen=True, kw_only=True)
class CalibrationReport(ProbabilisticObject):
    forecasts: tuple[Forecast, ...]
    count: int
    brier_score: float | None
    mean_probability: float | None
    observed_frequency: float | None
    slices: tuple[CalibrationSlice, ...]
    activity: Id
    method: str
    uncertainty: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("CalibrationReport.id must be RESULT-kind")
        if not isinstance(self.forecasts, tuple) or not all(
            isinstance(item, Forecast) for item in self.forecasts
        ):
            raise MalformedInputError(
                "CalibrationReport.forecasts must contain Forecast"
            )
        if len(self.forecasts) > MAX_FORECASTS:
            raise ResourceLimitError(
                f"CalibrationReport exceeds {MAX_FORECASTS} forecasts"
            )
        if self.count != len(self.forecasts):
            raise MalformedInputError("CalibrationReport.count must match forecasts")
        if isinstance(self.count, bool) or not isinstance(self.count, int):
            raise MalformedInputError("CalibrationReport.count must be an integer")
        if not isinstance(self.slices, tuple) or not all(
            isinstance(item, CalibrationSlice) for item in self.slices
        ):
            raise MalformedInputError(
                "CalibrationReport.slices must contain CalibrationSlice"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "CalibrationReport.activity must be ACTIVITY-kind"
            )
        if not isinstance(self.method, str) or not self.method:
            raise MalformedInputError("CalibrationReport.method must be non-empty")
        if self.count == 0:
            if (
                any(
                    value is not None
                    for value in (
                        self.brier_score,
                        self.mean_probability,
                        self.observed_frequency,
                    )
                )
                or not self.uncertainty
            ):
                raise MalformedInputError("empty calibration report must abstain")
            if self.slices:
                raise MalformedInputError(
                    "empty calibration report cannot contain subgroup slices"
                )
        else:
            if any(
                value is None
                for value in (
                    self.brier_score,
                    self.mean_probability,
                    self.observed_frequency,
                )
            ):
                raise MalformedInputError(
                    "non-empty calibration report requires raw metrics"
                )
            for name in (
                "brier_score",
                "mean_probability",
                "observed_frequency",
            ):
                _probability(getattr(self, name), f"CalibrationReport.{name}")
            labels = tuple(item.subgroup for item in self.slices)
            if len(set(labels)) != len(labels):
                raise MalformedInputError(
                    "CalibrationReport subgroup slices must be unique"
                )
            if set(labels) != {item.subgroup for item in self.forecasts}:
                raise MalformedInputError(
                    "CalibrationReport slices must cover forecast subgroups"
                )
            if sum(item.count for item in self.slices) != self.count:
                raise MalformedInputError(
                    "CalibrationReport slice counts must sum to count"
                )
