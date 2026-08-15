"""Evidence assessment: the auditable bearing of one evidence item on a claim.

The evidence module owns assessments of evidential support; it does not decide
claim truth (a validation/security concern). :func:`assess_evidence` is a
deterministic baseline over immutable inputs: it records, under a distinct
:class:`EvidenceActivity` carrying method/version/provenance/time, the assessed
:class:`EvidenceBearing` of an evidence item on its claim.

Bearing semantics (a CEG baseline decision, not hard-coded example behavior):

- ``SUPPORT`` / ``WEAKEN`` / ``NEUTRAL`` mirror the *declared* direction of the
  evidence item; the baseline never infers a direction itself.
- ``UNKNOWN`` is abstention: the evidence item carries no declared direction
  ("unknown is valid"). An assessment never guesses a truth value.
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

from .evidence_ import Evidence
from .object import EvidenceObject
from .uncertainty import Uncertainty

__all__ = [
    "EvidenceActivity",
    "EvidenceAssessment",
    "EvidenceBearing",
    "assess_evidence",
]

MAX_METHOD_LENGTH = 256


class EvidenceBearing(Enum):
    """The assessed evidential bearing of an evidence item on a claim.

    UNKNOWN is abstention (no declared direction); it is a valid result and
    never a truth verdict.
    """

    SUPPORT = "support"
    WEAKEN = "weaken"
    NEUTRAL = "neutral"
    UNKNOWN = "unknown"


@dataclass(frozen=True, kw_only=True)
class EvidenceActivity(EvidenceObject):
    """The distinct activity that performs one evidence assessment."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"EvidenceActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                f"EvidenceActivity.method must be a non-empty str, got {self.method!r}"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"EvidenceActivity.method exceeds {MAX_METHOD_LENGTH} chars"
            )


@dataclass(frozen=True, kw_only=True)
class EvidenceAssessment(EvidenceObject):
    """The auditable outcome of assessing one evidence item on a claim.

    ``evidence`` names the EVIDENCE-kind ``Id`` assessed; ``claim`` the
    CLAIM-kind ``Id`` it bears on; ``bearing`` is the classification;
    ``activity`` names the assessment activity; ``method`` is the method label.
    """

    evidence: Id
    evidence_version: Version
    claim: Id
    bearing: EvidenceBearing
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"EvidenceAssessment.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        if (
            not isinstance(self.evidence, Id)
            or self.evidence.kind is not IdKind.EVIDENCE
        ):
            raise MalformedInputError(
                f"EvidenceAssessment.evidence must be an EVIDENCE-kind Id, "
                f"got {self.evidence!r}"
            )
        if not isinstance(self.evidence_version, Version):
            raise MalformedInputError(
                "EvidenceAssessment.evidence_version must be a Version"
            )
        if not isinstance(self.claim, Id) or self.claim.kind is not IdKind.CLAIM:
            raise MalformedInputError(
                f"EvidenceAssessment.claim must be a CLAIM-kind Id, got {self.claim!r}"
            )
        if not isinstance(self.bearing, EvidenceBearing):
            raise MalformedInputError(
                f"EvidenceAssessment.bearing must be an EvidenceBearing, "
                f"got {self.bearing!r}"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "EvidenceAssessment.activity must be an ACTIVITY-kind Id"
            )
        if not isinstance(self.method, str) or self.method == "":
            raise MalformedInputError(
                "EvidenceAssessment.method must be a non-empty str"
            )
        if len(self.method) > MAX_METHOD_LENGTH:
            raise ResourceLimitError(
                f"EvidenceAssessment.method exceeds {MAX_METHOD_LENGTH} chars"
            )


def _assessment_id(activity: EvidenceActivity, evidence: Evidence) -> Id:
    # Result identity binds the activity and the assessed evidence (id and
    # version), so distinct assessments/revisions never collapse to one Id.
    # A stable digest bounds the derived id (core Id.value is capped), so
    # arbitrarily long evidence ids cannot overflow the id limit (DoS guard).
    # The digest deliberately binds id/version/claim only, not direction/link:
    # identity follows the versioned-record contract, and the bearing itself is
    # carried as data on the result, not folded into its identity.
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{evidence.id.kind.value}:{evidence.id.value}@{evidence.version}\x1f"
            f"{evidence.claim.kind.value}:{evidence.claim.value}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"evidence-assessment:{hint}:{digest}")


def assess_evidence(
    evidence: Evidence,
    activity: EvidenceActivity,
) -> EvidenceAssessment:
    """Assess the evidential bearing of ``evidence`` on its claim.

    Deterministic over immutable inputs. Abstains (``UNKNOWN``) when the
    evidence item carries no declared direction. Raises :class:`MalformedInputError`
    when arguments are not the required types or the activity shares the
    evidence's provenance reference.
    """

    if not isinstance(evidence, Evidence):
        raise MalformedInputError(
            f"assess_evidence evidence must be an Evidence, got {evidence!r}"
        )
    if not isinstance(activity, EvidenceActivity):
        raise MalformedInputError(
            f"assess_evidence activity must be an EvidenceActivity, got {activity!r}"
        )
    if activity.provenance == evidence.provenance:
        raise MalformedInputError(
            "assessment activity provenance must be distinct from evidence provenance"
        )

    if evidence.direction is None:
        bearing = EvidenceBearing.UNKNOWN
        uncertainty = Uncertainty(
            "the evidence item carries no declared bearing; abstaining"
        )
    else:
        bearing = EvidenceBearing(evidence.direction.value)
        uncertainty = None

    # The assessment's uncertainty reflects the assessment's own epistemic
    # state (abstention); it is not a copy of the assessed evidence's note,
    # which remains preserved on the immutable Evidence record itself. This
    # mirrors the sibling-module convention (e.g. context comparison) of
    # carrying derivation-specific uncertainty rather than propagating source
    # uncertainty onto derived results.
    return EvidenceAssessment(
        id=_assessment_id(activity, evidence),
        evidence=evidence.id,
        evidence_version=evidence.version,
        claim=evidence.claim,
        bearing=bearing,
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=uncertainty,
    )
