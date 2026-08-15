"""Approximation assessment: model-relationship classification.

The models module owns whether one model approximates another within a stated
validity domain (the EXAMPLES.md scale/approximation fixture; KNOWLEDGE_GRAPH.md
`approximates` relation). Assessment is deterministic over immutable inputs and
mirrors the *declared* approximation relationship on the narrower model; it
never infers one itself (models invariant: never guess semantics). A distinct
:class:`ApproximationActivity` carries the method/version/provenance/time, and
:func:`assess_approximation` returns an :class:`ApproximationResult` naming the
two models, the relation, and the carried validity domains.

Relation semantics (a CEG baseline decision, not hard-coded example behavior):

- ``APPROXIMATES``: the narrower model declares it approximates the broader
  model; the declared validity domains are carried.
- ``UNRELATED``: the narrower model declares approximation relationships but
  none target the broader model.
- ``UNDERSPECIFIED``: the narrower model declares no approximation relationship
  or only targets another broader-model revision; assessment abstains rather
  than guessing ("unknown is valid").

Whether a model is *empirically adequate* is a separate reasoning/validation
question; this baseline only mirrors declared approximation relationships.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)

from .model import Model
from .object import ModelObject
from .uncertainty import Uncertainty
from .validity_domain import ValidityDomain

__all__ = [
    "ApproximationActivity",
    "ApproximationRelation",
    "ApproximationResult",
    "assess_approximation",
]

MAX_METHOD_LENGTH = 256


class ApproximationRelation(Enum):
    """Stable relations between two models (subset of CEG relation labels)."""

    APPROXIMATES = "approximates"
    UNRELATED = "unrelated"
    UNDERSPECIFIED = "underspecified"


@dataclass(frozen=True, kw_only=True)
class ApproximationActivity(ModelObject):
    """The distinct activity that performs one approximation assessment."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"ApproximationActivity.id must be an ACTIVITY-kind Id, "
                f"got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"ApproximationActivity.method must be a non-empty str, "
                f"got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ApproximationActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class ApproximationResult(ModelObject):
    """The auditable outcome of assessing one model's approximation of another.

    ``narrow``/``broad`` name the two models assessed; ``relation`` is the
    classification; ``validity`` lists the declared validity domains carried
    when ``relation`` is ``APPROXIMATES``; ``activity`` names the assessment
    activity; ``method`` is the assessment method label.
    """

    narrow: Id
    narrow_version: Version
    broad: Id
    broad_version: Version
    relation: ApproximationRelation
    validity: tuple[ValidityDomain, ...] = ()
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"ApproximationResult.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        for name in ("narrow", "broad"):
            value = getattr(self, name)
            if not isinstance(value, Id):
                raise MalformedInputError(
                    f"ApproximationResult.{name} must be an Id, got {value!r}"
                )
            if value.kind is not IdKind.MODEL:
                raise MalformedInputError(
                    f"ApproximationResult.{name} must be a MODEL-kind Id, "
                    f"got {value.kind}"
                )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "ApproximationResult.activity must be an ACTIVITY-kind Id"
            )
        for name in ("narrow_version", "broad_version"):
            value = getattr(self, name)
            if not isinstance(value, Version):
                raise MalformedInputError(
                    f"ApproximationResult.{name} must be a Version, got {value!r}"
                )
        if not isinstance(self.relation, ApproximationRelation):
            raise MalformedInputError(
                f"ApproximationResult.relation must be an ApproximationRelation, "
                f"got {self.relation!r}"
            )
        if not isinstance(self.validity, tuple) or not all(
            isinstance(v, ValidityDomain) for v in self.validity
        ):
            raise MalformedInputError(
                "ApproximationResult.validity must be a tuple of ValidityDomain"
            )
        if len(self.validity) > 1_024:
            raise ResourceLimitError(
                "ApproximationResult.validity exceeds 1024 domains"
            )
        if self.validity and self.relation is not ApproximationRelation.APPROXIMATES:
            raise MalformedInputError(
                "ApproximationResult.validity is only valid for APPROXIMATES"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                "ApproximationResult.method must be a non-empty str"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"ApproximationResult.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _result_id(
    activity: ApproximationActivity,
    narrow: Model,
    broad: Model,
) -> Id:
    # Result identity binds the activity and both assessed models, so two
    # distinct assessments under the same activity never collapse to one Id.
    # A stable digest bounds the derived id (core Id.value is capped), so
    # arbitrarily long model ids cannot overflow the id limit (DoS guard).
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{narrow.id.kind.value}:{narrow.id.value}@{narrow.version}\x1f"
            f"{broad.id.kind.value}:{broad.id.value}@{broad.version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"approximation-result:{hint}:{digest}")


def assess_approximation(
    narrow: Model,
    broad: Model,
    activity: ApproximationActivity,
) -> ApproximationResult:
    """Assess whether ``narrow`` approximates ``broad`` under an auditable
    activity.

    Deterministic over immutable inputs; mirrors the declared approximation
    relationship on ``narrow``. Raises :class:`MalformedInputError` when
    arguments are not the required types or the activity shares a model's
    provenance reference.
    """

    if not isinstance(narrow, Model):
        raise MalformedInputError(
            f"assess_approximation narrow must be a Model, got {narrow!r}"
        )
    if not isinstance(broad, Model):
        raise MalformedInputError(
            f"assess_approximation broad must be a Model, got {broad!r}"
        )
    if not isinstance(activity, ApproximationActivity):
        raise MalformedInputError(
            f"assess_approximation activity must be an ApproximationActivity, "
            f"got {activity!r}"
        )
    if (
        activity.provenance == narrow.provenance
        or activity.provenance == broad.provenance
    ):
        raise MalformedInputError(
            "approximation activity provenance must be distinct from model provenance"
        )

    def make(
        relation: ApproximationRelation,
        validity: tuple[ValidityDomain, ...] = (),
        uncertainty: Uncertainty | None = None,
    ) -> ApproximationResult:
        return ApproximationResult(
            id=_result_id(activity, narrow, broad),
            narrow=narrow.id,
            narrow_version=narrow.version,
            broad=broad.id,
            broad_version=broad.version,
            relation=relation,
            validity=validity,
            activity=activity.id,
            method=activity.method,
            version=activity.version,
            provenance=activity.provenance,
            timestamp=activity.timestamp,
            uncertainty=uncertainty,
        )

    matched = tuple(
        a.validity
        for a in narrow.approximations
        if a.broader == broad.id and a.broader_version == broad.version
    )
    if matched:
        # Carry the declared validity domains for the approximation.
        return make(
            ApproximationRelation.APPROXIMATES,
            tuple(v for v in matched if v is not None),
            uncertainty=(
                Uncertainty(
                    "an approximation declaration has no stated validity domain"
                )
                if any(v is None for v in matched)
                else None
            ),
        )

    if any(a.broader == broad.id for a in narrow.approximations):
        return make(
            ApproximationRelation.UNDERSPECIFIED,
            uncertainty=Uncertainty(
                "approximation declaration targets a different broader-model version"
            ),
        )

    if narrow.approximations:
        # Declares approximations but none target this broader model.
        return make(ApproximationRelation.UNRELATED)

    # No declared approximation relationship: abstain rather than guess.
    return make(
        ApproximationRelation.UNDERSPECIFIED,
        uncertainty=Uncertainty("narrow model declares no approximation relationship"),
    )
