"""Comparison: a deterministic pairwise novelty comparison between a candidate
and one prior claim.

The novelty baseline is a two-stage comparison over immutable inputs
(docs/adr/0019-novelty-classification-baseline.md):

- Stage 1 (scoping): the candidate's :class:`Context` is aligned against the
  prior's :class:`Context` through the `context` module's :func:`compare_contexts`
  (an allowed upstream dependency). The scoping relation
  (:class:`ContextRelation`) decides whether the two claims are jointly scoped.
- Stage 2 (proposition identity): when jointly scoped, the candidate's
  proposition is compared against the prior's by canonical normalization
  (lowercase, whitespace-collapsed). Canonical equality is the identity baseline
  for ``DUPLICATE``; word-level semantic paraphrase is an open research target
  (docs/OPEN_PROBLEMS.md "Language: proposition normalization") and the baseline
  never guesses it.

Pairwise relation semantics (a CEG baseline decision, not hard-coded examples):

- ``DUPLICATE``: jointly scoped and canonically equal propositions (identity).
- ``REFINEMENT``: jointly scoped, differing propositions, and the candidate's
  context is the strict narrower applicability of the prior's (the candidate
  narrows an existing claim).
- ``UNDERSPECIFIED``: proposition meaning or context cannot be aligned by this
  exact baseline; the pair abstains rather than treating text inequality as
  semantic novelty.
- ``CONTEXT_MISMATCH``: the contexts are not jointly scoped (apparent
  contradiction; same words under a different reference frame).
- ``UNDERSPECIFIED``: the contexts cannot be scoped; the pair abstains.

The comparison runs under a distinct :class:`NoveltyActivity` (audit boundary;
its provenance must be distinct from the input records) and internally drives a
dedicated, deterministic context-comparison activity whose provenance is derived
and therefore never collides with an input context's provenance.

The relation is never a truth verdict; novelty classification is a proposal
consumed by validation and AI (docs/MODULE_MAP.md).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from context import (
    ComparisonActivity,
    CompatibilityResult,
    ContextRelation,
    compare_contexts,
)
from core import (
    Id,
    IdKind,
    MalformedInputError,
    Version,
)

from ._validation import validate_untrusted_text
from .candidate import Candidate
from .object import NoveltyObject
from .uncertainty import Uncertainty

if TYPE_CHECKING:
    from .classify import NoveltyActivity

__all__ = ["Comparison", "ComparisonRelation", "compare"]

MAX_METHOD_LENGTH = 256


class ComparisonRelation(Enum):
    """Stable pairwise relations between a candidate and one prior claim."""

    DUPLICATE = "duplicate"
    REFINEMENT = "refinement"
    CONTEXT_MISMATCH = "context_mismatch"
    UNDERSPECIFIED = "underspecified"


@dataclass(frozen=True, kw_only=True)
class Comparison(NoveltyObject):
    """The auditable outcome of comparing one candidate against one prior.

    ``candidate``/``prior`` name the two claims compared (CLAIM-kind Ids) with
    their exact revisions. ``relation`` is the pairwise classification;
    ``context_relation`` records the stage-1 scoping relation from the context
    module's comparison; ``refinement`` names the narrower context when the
    scoping relation is ``REFINEMENT``; ``activity`` names the novelty activity
    and ``method`` its method label.
    """

    candidate: Id
    candidate_version: Version
    prior: Id
    prior_version: Version
    relation: ComparisonRelation
    context_relation: ContextRelation
    candidate_context: Id
    candidate_context_version: Version
    prior_context: Id
    prior_context_version: Version
    context_comparison: CompatibilityResult
    refinement: Id | None = None
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError(
                f"Comparison.id must be a RESULT-kind Id, got {self.id.kind}"
            )
        for name in ("candidate", "prior"):
            value = getattr(self, name)
            if not isinstance(value, Id) or value.kind is not IdKind.CLAIM:
                raise MalformedInputError(
                    f"Comparison.{name} must be a CLAIM-kind Id, got {value!r}"
                )
        for name in ("candidate_version", "prior_version"):
            value = getattr(self, name)
            if not isinstance(value, Version):
                raise MalformedInputError(
                    f"Comparison.{name} must be a Version, got {value!r}"
                )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError("Comparison.activity must be an ACTIVITY-kind Id")
        if not isinstance(self.relation, ComparisonRelation):
            raise MalformedInputError(
                f"Comparison.relation must be a ComparisonRelation, "
                f"got {self.relation!r}"
            )
        if not isinstance(self.context_relation, ContextRelation):
            raise MalformedInputError(
                f"Comparison.context_relation must be a ContextRelation, "
                f"got {self.context_relation!r}"
            )
        for name in ("candidate_context", "prior_context"):
            value = getattr(self, name)
            if not isinstance(value, Id) or value.kind is not IdKind.CONTEXT:
                raise MalformedInputError(
                    f"Comparison.{name} must be a CONTEXT-kind Id"
                )
        for name in ("candidate_context_version", "prior_context_version"):
            if not isinstance(getattr(self, name), Version):
                raise MalformedInputError(f"Comparison.{name} must be a Version")
        if not isinstance(self.context_comparison, CompatibilityResult):
            raise MalformedInputError(
                "Comparison.context_comparison must be a CompatibilityResult"
            )
        if (
            self.context_comparison.left != self.candidate_context
            or self.context_comparison.left_version != self.candidate_context_version
            or self.context_comparison.right != self.prior_context
            or self.context_comparison.right_version != self.prior_context_version
        ):
            raise MalformedInputError(
                "Comparison.context_comparison must match both context revisions"
            )
        if self.context_comparison.relation is not self.context_relation:
            raise MalformedInputError(
                "Comparison.context_relation must match context_comparison"
            )
        if self.context_comparison.refinement != self.refinement:
            raise MalformedInputError(
                "Comparison.refinement must match context_comparison"
            )
        if self.context_comparison.activity == self.activity:
            raise MalformedInputError(
                "context and novelty comparisons require distinct activities"
            )
        if self.context_comparison.provenance == self.provenance:
            raise MalformedInputError(
                "context and novelty comparisons require distinct provenance"
            )
        if (
            self.relation is ComparisonRelation.UNDERSPECIFIED
            and self.uncertainty is None
        ):
            raise MalformedInputError(
                "UNDERSPECIFIED comparison requires explicit uncertainty"
            )
        if self.refinement is not None:
            if not isinstance(self.refinement, Id):
                raise MalformedInputError(
                    f"Comparison.refinement must be an Id or None, "
                    f"got {self.refinement!r}"
                )
            if self.refinement.kind is not IdKind.CONTEXT:
                raise MalformedInputError(
                    "Comparison.refinement must be a CONTEXT-kind Id"
                )
        # Consistency: the pairwise relation must be implied by the scoping
        # relation and the refinement naming.
        if self.context_relation is ContextRelation.CONTEXT_MISMATCH:
            if self.relation is not ComparisonRelation.CONTEXT_MISMATCH:
                raise MalformedInputError(
                    "CONTEXT_MISMATCH scoping requires a CONTEXT_MISMATCH relation"
                )
        elif self.context_relation is ContextRelation.UNDERSPECIFIED:
            if self.relation is not ComparisonRelation.UNDERSPECIFIED:
                raise MalformedInputError(
                    "UNDERSPECIFIED scoping requires an UNDERSPECIFIED relation"
                )
        elif self.context_relation is ContextRelation.REFINEMENT:
            if self.relation not in (
                ComparisonRelation.REFINEMENT,
                ComparisonRelation.UNDERSPECIFIED,
            ):
                raise MalformedInputError(
                    "REFINEMENT scoping allows only REFINEMENT/UNDERSPECIFIED"
                )
            if self.relation is ComparisonRelation.REFINEMENT and (
                self.refinement is None or self.refinement != self.candidate_context
            ):
                raise MalformedInputError(
                    "REFINEMENT relation requires the candidate context to be narrower"
                )
        elif self.context_relation is ContextRelation.COMPATIBLE:
            if self.relation is ComparisonRelation.REFINEMENT:
                raise MalformedInputError(
                    "COMPATIBLE scoping cannot yield a REFINEMENT relation"
                )
            if self.relation is ComparisonRelation.CONTEXT_MISMATCH:
                raise MalformedInputError(
                    "COMPATIBLE scoping cannot yield CONTEXT_MISMATCH"
                )
        else:  # pragma: no cover - guarded by isinstance above
            raise MalformedInputError("Comparison.context_relation is unsupported")
        if (
            self.refinement is not None
            and self.context_relation is not ContextRelation.REFINEMENT
        ):
            raise MalformedInputError(
                "Comparison.refinement is only valid for a REFINEMENT scoping"
            )
        validate_untrusted_text(
            self.method,
            owner="Comparison.method",
            limit=MAX_METHOD_LENGTH,
        )


def _canonical(proposition: str) -> str:
    """Canonical identity form of a proposition (lowercase, whitespace-collapsed).

    This is the identity baseline for ``DUPLICATE``; word-level semantic
    paraphrase is an open research target and is never guessed here.
    """
    return " ".join(proposition.lower().split())


def _comparison_id(
    activity: NoveltyActivity,
    candidate: Candidate,
    prior: Candidate,
) -> Id:
    # Binds the novelty activity and both claims' identities/revisions so two
    # distinct comparisons never collapse to one Id, and long ids cannot
    # overflow the core id limit (DoS guard).
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{candidate.id.kind.value}:{candidate.id.value}@{candidate.claim_version}\x1f"
            f"{prior.id.kind.value}:{prior.id.value}@{prior.claim_version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.RESULT, f"comparison:{hint}:{digest}")


def _context_activity_id(
    activity: NoveltyActivity,
    candidate: Candidate,
    prior: Candidate,
) -> Id:
    digest = hashlib.sha256(
        (
            f"{activity.id.kind.value}:{activity.id.value}@{activity.version}\x1f"
            f"{candidate.id.kind.value}:{candidate.id.value}@{candidate.claim_version}\x1f"
            f"{prior.id.kind.value}:{prior.id.value}@{prior.claim_version}"
        ).encode()
    ).hexdigest()
    hint = activity.id.value[:128]
    return Id(IdKind.ACTIVITY, f"novelty-scope:{hint}:{digest}")


def compare(
    candidate: Candidate,
    prior: Candidate,
    activity: NoveltyActivity,
) -> Comparison:
    """Compare one candidate claim against one prior claim under a distinct
    auditable activity.

    Deterministic over immutable inputs. Raises :class:`MalformedInputError`
    when arguments are not the required types or the activity shares a record's
    provenance reference. An under-specified scoping or unsupported proposition
    alignment yields an ``UNDERSPECIFIED`` pairwise relation (abstention, not an
    error).
    """

    from .classify import NoveltyActivity

    if not isinstance(candidate, Candidate):
        raise MalformedInputError(
            f"compare candidate must be a Candidate, got {candidate!r}"
        )
    if not isinstance(prior, Candidate):
        raise MalformedInputError(f"compare prior must be a Candidate, got {prior!r}")
    if not isinstance(activity, NoveltyActivity):
        raise MalformedInputError(
            f"compare activity must be a NoveltyActivity, got {activity!r}"
        )
    if activity.provenance in (
        candidate.provenance,
        candidate.context.provenance,
        prior.provenance,
        prior.context.provenance,
    ) or activity.context_provenance in (
        candidate.provenance,
        candidate.context.provenance,
        prior.provenance,
        prior.context.provenance,
    ):
        raise MalformedInputError(
            "novelty and context activity provenance must be distinct from all input provenance"
        )

    ctx_activity = ComparisonActivity(
        id=_context_activity_id(activity, candidate, prior),
        version=Version(1),
        provenance=activity.context_provenance,
        timestamp=activity.timestamp,
        method="ceg.novelty.context-scope-v1",
    )
    ctx_result = compare_contexts(candidate.context, prior.context, ctx_activity)
    ctx_rel = ctx_result.relation
    refinement = ctx_result.refinement

    if ctx_rel is ContextRelation.UNDERSPECIFIED:
        relation = ComparisonRelation.UNDERSPECIFIED
    elif ctx_rel is ContextRelation.CONTEXT_MISMATCH:
        relation = ComparisonRelation.CONTEXT_MISMATCH
    elif (
        ctx_rel is ContextRelation.REFINEMENT
        and refinement == candidate.context.id
        and _canonical(candidate.proposition) == _canonical(prior.proposition)
    ):
        # The same proposition under a strictly narrower candidate context is
        # a context refinement, not an exact duplicate.
        relation = ComparisonRelation.REFINEMENT
    elif ctx_rel is ContextRelation.COMPATIBLE and _canonical(
        candidate.proposition
    ) == _canonical(prior.proposition):
        relation = ComparisonRelation.DUPLICATE
    else:
        # Text inequality does not establish semantic distinctness. The
        # baseline deliberately abstains until a benchmarked semantic or
        # reasoning adapter can align propositions.
        relation = ComparisonRelation.UNDERSPECIFIED

    uncertainty = None
    if relation is ComparisonRelation.UNDERSPECIFIED:
        uncertainty = Uncertainty(
            "context comparison is under-specified"
            if ctx_rel is ContextRelation.UNDERSPECIFIED
            else "proposition meaning is unsupported by the exact baseline"
        )

    return Comparison(
        id=_comparison_id(activity, candidate, prior),
        candidate=candidate.id,
        candidate_version=candidate.claim_version,
        prior=prior.id,
        prior_version=prior.claim_version,
        relation=relation,
        context_relation=ctx_rel,
        candidate_context=candidate.context.id,
        candidate_context_version=candidate.context.version,
        prior_context=prior.context.id,
        prior_context_version=prior.context.version,
        context_comparison=ctx_result,
        refinement=refinement,
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=uncertainty,
    )
