"""Novelty classification: aggregate a candidate's novelty against a set of
prior claims, with abstention.

The novelty contract (ceg/novelty/AGENTS.md) owns multi-stage comparison and
abstaining novelty classification. :func:`assess_novelty` runs a deterministic,
auditable baseline over immutable inputs under a distinct
:class:`NoveltyActivity`:

- it pairwise compares the candidate against every provided prior claim
  (:func:`compare`, two stages: context scoping then proposition identity);
- it aggregates the pairwise relations into one :class:`NoveltyClass`;
- it abstains (:class:`NoveltyClass.ABSTAIN`) rather than guessing when the
  scoping is under-specified or the pairwise signals conflict ("unknown is
  valid").

Aggregation semantics (a CEG baseline decision, not hard-coded examples):

- ``DUPLICATE`` if any pair is a duplicate (identity: the candidate repeats an
  existing claim; no new claim).
- ``CONTEXT_MISMATCH`` if any pair is not jointly scoped and no duplicate
  (apparent contradiction; not jointly scoped).
- ``REFINEMENT`` if any pair is a refinement and no duplicate/mismatch.
- ``ABSTAIN`` otherwise: no priors were supplied, proposition meaning is not
  aligned by the exact baseline, a prior context is under-specified, or the
  pairwise signals conflict (e.g. both a mismatch and a refinement).

A ``NOVEL_CLAIM`` verdict is relative to the *provided* prior claims only and
carries an uncertainty note; it is never a truth claim about global novelty and
is consumed by validation and AI as a proposal (docs/MODULE_MAP.md).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

from context import ContextRelation
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    Version,
)

from ._validation import validate_untrusted_text
from .candidate import Candidate
from .comparison import Comparison, ComparisonRelation, compare
from .object import NoveltyObject
from .selection import PriorSelection, SelectionCoverage
from .uncertainty import Uncertainty

__all__ = [
    "NoveltyActivity",
    "NoveltyAssessment",
    "NoveltyClass",
    "assess_novelty",
    "assess_selected_novelty",
]

MAX_METHOD_LENGTH = 256
MAX_PRIORS = 1_000


class NoveltyClass(Enum):
    """The overall novelty classification of a candidate against prior claims.

    The exact/context baseline emits DUPLICATE, REFINEMENT, CONTEXT_MISMATCH,
    and ABSTAIN. NOVEL_CLAIM is reserved for a future benchmarked method;
    semantic paraphrase, entailment (lemma), logical contradiction, and
    approximation classes remain open research targets.
    """

    NOVEL_CLAIM = "novel_claim"
    DUPLICATE = "duplicate"
    REFINEMENT = "refinement"
    CONTEXT_MISMATCH = "context_mismatch"
    ABSTAIN = "abstain"


@dataclass(frozen=True, kw_only=True)
class NoveltyActivity(NoveltyObject):
    """The distinct activity that performs one novelty assessment."""

    method: str
    context_provenance: ProvenanceRef

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                f"NoveltyActivity.id must be an ACTIVITY-kind Id, got {self.id.kind}"
            )
        validate_untrusted_text(
            self.method,
            owner="NoveltyActivity.method",
            limit=MAX_METHOD_LENGTH,
        )
        if self.context_provenance is None:
            raise MissingProvenanceError(
                "NoveltyActivity requires context comparison provenance"
            )
        if not isinstance(self.context_provenance, ProvenanceRef):
            raise MalformedInputError(
                "NoveltyActivity.context_provenance must be a ProvenanceRef"
            )
        if self.context_provenance == self.provenance:
            raise MalformedInputError(
                "novelty and context comparison activities require distinct provenance"
            )


def _classify(comparisons: tuple[Comparison, ...]) -> NoveltyClass:
    """The deterministic aggregation of pairwise relations into a class."""
    relations = tuple(comparison.relation for comparison in comparisons)
    if any(relation is ComparisonRelation.DUPLICATE for relation in relations):
        return NoveltyClass.DUPLICATE
    has_mismatch = any(
        relation is ComparisonRelation.CONTEXT_MISMATCH for relation in relations
    )
    has_refinement = any(
        relation is ComparisonRelation.REFINEMENT for relation in relations
    )
    if has_mismatch and has_refinement:
        return NoveltyClass.ABSTAIN
    if has_mismatch:
        return NoveltyClass.CONTEXT_MISMATCH
    if has_refinement:
        return NoveltyClass.REFINEMENT
    # Missing priors and unresolved proposition meaning both abstain. Text
    # inequality and an empty recall set do not establish global novelty.
    return NoveltyClass.ABSTAIN


@dataclass(frozen=True, kw_only=True)
class NoveltyAssessment(NoveltyObject):
    """The auditable result of assessing a candidate against prior claims.

    ``candidate``/``candidate_version`` name the assessed claim and its revision;
    ``priors`` lists the prior claim Ids considered, in order; ``comparisons``
    holds one :class:`Comparison` per prior; ``classification`` is the aggregated
    :class:`NoveltyClass`; ``activity`` names the novelty activity and ``method``
    its method label. The classification is derived deterministically from the
    comparisons, so a manually constructed assessment must be self-consistent.
    """

    candidate: Id
    candidate_version: Version
    priors: tuple[Id, ...]
    prior_versions: tuple[Version, ...]
    comparisons: tuple[Comparison, ...]
    classification: NoveltyClass
    activity: Id
    method: str
    prior_selection: PriorSelection | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"NoveltyAssessment.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        if (
            not isinstance(self.candidate, Id)
            or self.candidate.kind is not IdKind.CLAIM
        ):
            raise MalformedInputError(
                "NoveltyAssessment.candidate must be a CLAIM-kind Id"
            )
        if not isinstance(self.candidate_version, Version):
            raise MalformedInputError(
                "NoveltyAssessment.candidate_version must be a Version"
            )
        if not isinstance(self.priors, tuple) or not all(
            isinstance(value, Id) and value.kind is IdKind.CLAIM
            for value in self.priors
        ):
            raise MalformedInputError(
                "NoveltyAssessment.priors must be a tuple of CLAIM-kind Id"
            )
        if len(self.priors) > MAX_PRIORS:
            raise ResourceLimitError(
                f"NoveltyAssessment exceeds {MAX_PRIORS} prior claims"
            )
        if not isinstance(self.prior_versions, tuple) or not all(
            isinstance(value, Version) for value in self.prior_versions
        ):
            raise MalformedInputError(
                "NoveltyAssessment.prior_versions must be a tuple of Version"
            )
        if len(self.prior_versions) != len(self.priors):
            raise MalformedInputError(
                "NoveltyAssessment.prior_versions must align with priors"
            )
        if not isinstance(self.comparisons, tuple) or not all(
            isinstance(value, Comparison) for value in self.comparisons
        ):
            raise MalformedInputError(
                "NoveltyAssessment.comparisons must be a tuple of Comparison"
            )
        if len(self.comparisons) > MAX_PRIORS:
            raise ResourceLimitError(
                f"NoveltyAssessment exceeds {MAX_PRIORS} comparisons"
            )
        # Comparisons must reference the assessed candidate at its revision and
        # each prior must appear in the comparisons in order (the assessment is
        # exactly the pairwise evaluation of candidate against priors).
        for comparison in self.comparisons:
            if (
                comparison.candidate != self.candidate
                or comparison.candidate_version != self.candidate_version
            ):
                raise MalformedInputError(
                    "NoveltyAssessment comparison must match the candidate revision"
                )
            if comparison.provenance != self.provenance:
                raise MalformedInputError(
                    "NoveltyAssessment comparison envelope must match the assessment"
                )
            if (
                comparison.activity != self.activity
                or comparison.method != self.method
                or comparison.version != self.version
                or comparison.timestamp != self.timestamp
            ):
                raise MalformedInputError(
                    "NoveltyAssessment comparison activity envelope must match"
                )
        if tuple(comparison.prior for comparison in self.comparisons) != self.priors:
            raise MalformedInputError(
                "NoveltyAssessment.priors must equal comparison priors in order"
            )
        if (
            tuple(comparison.prior_version for comparison in self.comparisons)
            != self.prior_versions
        ):
            raise MalformedInputError(
                "NoveltyAssessment.prior_versions must equal comparison revisions"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "NoveltyAssessment.activity must be an ACTIVITY-kind Id"
            )
        validate_untrusted_text(
            self.method,
            owner="NoveltyAssessment.method",
            limit=MAX_METHOD_LENGTH,
        )
        if not isinstance(self.classification, NoveltyClass):
            raise MalformedInputError(
                "NoveltyAssessment.classification must be a NoveltyClass"
            )
        if self.prior_selection is not None:
            if not isinstance(self.prior_selection, PriorSelection):
                raise MalformedInputError(
                    "NoveltyAssessment.prior_selection must be a PriorSelection or None"
                )
            selected = self.prior_selection.resolved
            if (
                tuple(item.prior.id for item in selected) != self.priors
                or tuple(item.prior.claim_version for item in selected)
                != self.prior_versions
            ):
                raise MalformedInputError(
                    "NoveltyAssessment priors must match its prior selection"
                )
        expected_classification = _classify(self.comparisons)
        if (
            self.prior_selection is not None
            and self.prior_selection.coverage is SelectionCoverage.TRUNCATED
        ):
            expected_classification = NoveltyClass.ABSTAIN
        if self.classification is not expected_classification:
            raise MalformedInputError(
                "NoveltyAssessment.classification must be derived from its comparisons"
            )
        if self.classification is NoveltyClass.ABSTAIN and self.uncertainty is None:
            raise MalformedInputError(
                "ABSTAIN assessment requires explicit uncertainty"
            )


def _assessment_id(
    activity: NoveltyActivity,
    candidate: Candidate,
    comparisons: tuple[Comparison, ...],
    prior_selection: PriorSelection | None,
) -> Id:
    # Binds the activity and the candidate/prior identities and revisions so two
    # distinct assessments never collapse to one Id; long ids cannot overflow the
    # core id limit (DoS guard).
    content = "\x1f".join(
        f"{comparison.prior.kind.value}:{comparison.prior.value}@"
        f"{comparison.prior_version}"
        for comparison in comparisons
    )
    selection_binding = (
        "explicit-priors"
        if prior_selection is None
        else f"{prior_selection.id.value}@{prior_selection.version}"
    )
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{candidate.id.kind.value}:{candidate.id.value}@{candidate.claim_version}"
            f"\x1f{selection_binding}\x1f{content}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"novelty-assessment:{hint}:{digest}")


def _abstention_reason(
    comparisons: tuple[Comparison, ...],
    prior_selection: PriorSelection | None,
) -> str:
    if (
        prior_selection is not None
        and prior_selection.coverage is SelectionCoverage.TRUNCATED
    ):
        return "prior retrieval was truncated; novelty cannot be established"
    if not comparisons:
        return "no prior claims were supplied; novelty cannot be established"
    if any(
        comparison.context_relation is ContextRelation.UNDERSPECIFIED
        for comparison in comparisons
    ):
        return "a prior context is under-specified; novelty cannot be scoped"
    if any(
        comparison.relation is ComparisonRelation.UNDERSPECIFIED
        for comparison in comparisons
    ):
        return "proposition meaning is unsupported by the exact baseline"
    return "conflicting pairwise novelty signals; ambiguous"


def _assess_novelty(
    candidate: Candidate,
    priors: tuple[Candidate, ...],
    activity: NoveltyActivity,
    prior_selection: PriorSelection | None,
) -> NoveltyAssessment:
    """Assess the novelty of ``candidate`` against the provided ``priors``.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types or the activity shares a record's
    provenance reference; raises :class:`ResourceLimitError` when the prior set
    exceeds a resource bound. Abstention is a valid result ("unknown is valid"),
    never an error.
    """

    if not isinstance(candidate, Candidate):
        raise MalformedInputError(
            f"assess_novelty candidate must be a Candidate, got {candidate!r}"
        )
    if not isinstance(priors, tuple) or not all(
        isinstance(prior, Candidate) for prior in priors
    ):
        raise MalformedInputError(
            f"assess_novelty priors must be a tuple of Candidate, got {priors!r}"
        )
    if not isinstance(activity, NoveltyActivity):
        raise MalformedInputError(
            f"assess_novelty activity must be a NoveltyActivity, got {activity!r}"
        )
    if prior_selection is not None and not isinstance(prior_selection, PriorSelection):
        raise MalformedInputError(
            "assess_novelty prior_selection must be a PriorSelection or None"
        )
    if len(priors) > MAX_PRIORS:
        raise ResourceLimitError(f"assess_novelty exceeds {MAX_PRIORS} prior claims")
    prior_revisions = tuple((prior.id, prior.claim_version) for prior in priors)
    if len(set(prior_revisions)) != len(prior_revisions):
        raise AdversarialInputError(
            "duplicate prior claim revisions make novelty evidence ambiguous"
        )
    if len({prior.id for prior in priors}) != len(priors):
        raise AdversarialInputError(
            "multiple revisions of one prior claim require an explicit stale-version policy"
        )
    if (candidate.id, candidate.claim_version) in prior_revisions:
        raise AdversarialInputError(
            "candidate revision cannot be replayed as its own prior"
        )
    if (
        prior_selection is not None
        and tuple(item.prior for item in prior_selection.resolved) != priors
    ):
        raise MalformedInputError(
            "assessment priors must exactly match the version-pinned selection"
        )
    if (
        activity.provenance
        in (
            candidate.provenance,
            candidate.context.provenance,
        )
        or activity.context_provenance
        in (
            candidate.provenance,
            candidate.context.provenance,
        )
        or any(
            activity.provenance in (prior.provenance, prior.context.provenance)
            or activity.context_provenance
            in (prior.provenance, prior.context.provenance)
            for prior in priors
        )
        or (
            prior_selection is not None
            and (
                activity.provenance == prior_selection.provenance
                or activity.context_provenance == prior_selection.provenance
            )
        )
    ):
        raise MalformedInputError(
            "novelty and context activity provenance must be distinct from input provenance"
        )

    comparisons = tuple(compare(candidate, prior, activity) for prior in priors)
    classification = _classify(comparisons)
    if (
        prior_selection is not None
        and prior_selection.coverage is SelectionCoverage.TRUNCATED
    ):
        classification = NoveltyClass.ABSTAIN
    uncertainty: Uncertainty | None
    if classification is NoveltyClass.ABSTAIN:
        uncertainty = Uncertainty(_abstention_reason(comparisons, prior_selection))
    else:
        uncertainty = None

    return NoveltyAssessment(
        id=_assessment_id(activity, candidate, comparisons, prior_selection),
        candidate=candidate.id,
        candidate_version=candidate.claim_version,
        priors=tuple(prior.id for prior in priors),
        prior_versions=tuple(prior.claim_version for prior in priors),
        comparisons=comparisons,
        classification=classification,
        activity=activity.id,
        method=activity.method,
        prior_selection=prior_selection,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=uncertainty,
    )


def assess_novelty(
    candidate: Candidate,
    priors: tuple[Candidate, ...],
    activity: NoveltyActivity,
) -> NoveltyAssessment:
    """Assess an explicit caller-supplied prior set under ADR 0019.

    Use :func:`assess_selected_novelty` when priors came from retrieval so the
    complete selection trace and coverage state remain auditable.
    """

    return _assess_novelty(candidate, priors, activity, None)


def assess_selected_novelty(
    candidate: Candidate,
    prior_selection: PriorSelection,
    activity: NoveltyActivity,
) -> NoveltyAssessment:
    """Assess exactly the claims in a version-pinned prior selection."""

    if not isinstance(prior_selection, PriorSelection):
        raise MalformedInputError(
            "assess_selected_novelty prior_selection must be a PriorSelection"
        )
    priors = tuple(item.prior for item in prior_selection.resolved)
    return _assess_novelty(candidate, priors, activity, prior_selection)
