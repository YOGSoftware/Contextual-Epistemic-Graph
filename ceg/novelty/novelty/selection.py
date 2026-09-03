"""Lossless, version-pinned retrieval-to-novelty prior selection.

ADR 0021 assigns semantic claim resolution to novelty while retrieval retains
candidate discovery.  This module pairs every recalled graph-node candidate
with the exact claim record it names, preserves the complete retrieval and
optional reasoning envelopes, and records whether the bounded search was
complete, empty, or truncated.  Retrieval scores and reasoning payloads remain
audit evidence; neither is reinterpreted as novelty or truth.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum

from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    ResourceLimitError,
    StaleVersionError,
)
from reasoning import CompositeAssessment
from retrieval import Candidate as RetrievalCandidate
from retrieval import Query, Ranking, RetrievalActivity

from ._validation import validate_untrusted_text
from .candidate import Candidate
from .object import NoveltyObject

__all__ = [
    "PriorSelection",
    "PriorSelectionActivity",
    "ResolvedPrior",
    "SelectionCoverage",
    "select_priors",
]

MAX_METHOD_LENGTH = 256
MAX_PRIORS = 1_000
MAX_REASONING_RESULTS = 1_000


class SelectionCoverage(Enum):
    """Coverage of one recorded, bounded retrieval execution."""

    EMPTY = "empty"
    COMPLETE = "complete"
    TRUNCATED = "truncated"


@dataclass(frozen=True, kw_only=True)
class PriorSelectionActivity(NoveltyObject):
    """The distinct activity resolving recalled nodes to exact claim records."""

    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError(
                "PriorSelectionActivity.id must be an ACTIVITY-kind Id"
            )
        validate_untrusted_text(
            self.method,
            owner="PriorSelectionActivity.method",
            limit=MAX_METHOD_LENGTH,
        )


@dataclass(frozen=True, kw_only=True)
class ResolvedPrior:
    """One complete retrieval candidate paired with its exact claim record."""

    retrieval: RetrievalCandidate
    prior: Candidate

    def __post_init__(self) -> None:
        if not isinstance(self.retrieval, RetrievalCandidate):
            raise MalformedInputError(
                "ResolvedPrior.retrieval must be a retrieval Candidate"
            )
        if not isinstance(self.prior, Candidate):
            raise MalformedInputError("ResolvedPrior.prior must be a novelty Candidate")
        if self.retrieval.entity is None or self.retrieval.entity_version is None:
            raise MalformedInputError(
                "retrieval candidate has no version-pinned entity mapping"
            )
        if self.retrieval.entity.kind is not IdKind.CLAIM:
            raise MalformedInputError(
                "novelty prior selection requires a CLAIM-kind entity mapping"
            )
        if self.retrieval.entity != self.prior.id:
            raise MalformedInputError(
                "resolved prior identity does not match retrieval entity"
            )
        if self.retrieval.entity_version != self.prior.claim_version:
            raise StaleVersionError(
                "resolved prior revision does not match retrieval entity revision"
            )


def _coverage(ranking: Ranking) -> SelectionCoverage:
    if ranking.total_matches == 0:
        return SelectionCoverage.EMPTY
    if ranking.truncated:
        return SelectionCoverage.TRUNCATED
    return SelectionCoverage.COMPLETE


@dataclass(frozen=True, kw_only=True)
class PriorSelection(NoveltyObject):
    """The complete, auditable source trace for an ordered novelty prior set."""

    ranking: Ranking
    query: Query
    retrieval_activity: RetrievalActivity
    resolved: tuple[ResolvedPrior, ...]
    reasoning: tuple[CompositeAssessment, ...]
    coverage: SelectionCoverage
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("PriorSelection.id must be a RESULT-kind Id")
        if not isinstance(self.ranking, Ranking):
            raise MalformedInputError("PriorSelection.ranking must be a Ranking")
        if not isinstance(self.query, Query):
            raise MalformedInputError("PriorSelection.query must be a Query")
        if not isinstance(self.retrieval_activity, RetrievalActivity):
            raise MalformedInputError(
                "PriorSelection.retrieval_activity must be a RetrievalActivity"
            )
        if (
            self.ranking.query != self.query.id
            or self.ranking.query_version != self.query.version
        ):
            raise MalformedInputError(
                "PriorSelection query must match the ranking query revision"
            )
        if self.ranking.candidate_limit != self.query.max_candidates:
            raise MalformedInputError(
                "PriorSelection ranking limit must match the query candidate limit"
            )
        retrieval = self.retrieval_activity
        if (
            self.ranking.activity != retrieval.id
            or self.ranking.version != retrieval.version
            or self.ranking.provenance != retrieval.provenance
            or self.ranking.timestamp != retrieval.timestamp
            or self.ranking.method != retrieval.method
        ):
            raise MalformedInputError(
                "PriorSelection retrieval activity must match the ranking envelope"
            )
        if not isinstance(self.resolved, tuple) or not all(
            isinstance(item, ResolvedPrior) for item in self.resolved
        ):
            raise MalformedInputError(
                "PriorSelection.resolved must be a tuple of ResolvedPrior"
            )
        if len(self.resolved) > MAX_PRIORS:
            raise ResourceLimitError(
                f"PriorSelection exceeds {MAX_PRIORS} resolved priors"
            )
        if tuple(item.retrieval for item in self.resolved) != self.ranking.candidates:
            raise MalformedInputError(
                "PriorSelection must resolve every ranking candidate in order"
            )
        revisions = tuple(
            (item.prior.id, item.prior.claim_version) for item in self.resolved
        )
        if len(set(revisions)) != len(revisions):
            raise AdversarialInputError(
                "duplicate resolved claim revisions make prior selection ambiguous"
            )
        if len({identity for identity, _ in revisions}) != len(revisions):
            raise AdversarialInputError(
                "multiple resolved revisions of one claim are not permitted"
            )
        if not isinstance(self.reasoning, tuple) or not all(
            isinstance(item, CompositeAssessment) for item in self.reasoning
        ):
            raise MalformedInputError(
                "PriorSelection.reasoning must be CompositeAssessment values"
            )
        if len(self.reasoning) > MAX_REASONING_RESULTS:
            raise ResourceLimitError(
                f"PriorSelection exceeds {MAX_REASONING_RESULTS} reasoning results"
            )
        reasoning_revisions = tuple((item.id, item.version) for item in self.reasoning)
        if len(set(reasoning_revisions)) != len(reasoning_revisions):
            raise AdversarialInputError(
                "duplicate reasoning result revisions are not permitted"
            )
        expected_targets = {
            (item.prior.id, item.prior.claim_version, item.prior.context)
            for item in self.resolved
        }
        if any(
            (item.target, item.target_version, item.context) not in expected_targets
            for item in self.reasoning
        ):
            raise MalformedInputError(
                "reasoning results must target a resolved prior revision and context"
            )
        if not isinstance(self.coverage, SelectionCoverage):
            raise MalformedInputError(
                "PriorSelection.coverage must be a SelectionCoverage"
            )
        if self.coverage is not _coverage(self.ranking):
            raise MalformedInputError(
                "PriorSelection.coverage must be derived from ranking counts"
            )
        if (
            not isinstance(self.activity, Id)
            or self.activity.kind is not IdKind.ACTIVITY
        ):
            raise MalformedInputError(
                "PriorSelection.activity must be an ACTIVITY-kind Id"
            )
        validate_untrusted_text(
            self.method,
            owner="PriorSelection.method",
            limit=MAX_METHOD_LENGTH,
        )


def _selection_id(
    activity: PriorSelectionActivity,
    ranking: Ranking,
    resolved: tuple[ResolvedPrior, ...],
    reasoning: tuple[CompositeAssessment, ...],
) -> Id:
    bindings = [
        f"{item.prior.id.value}@{item.prior.claim_version}:"
        f"{item.retrieval.id.value}@{item.retrieval.version}"
        for item in resolved
    ]
    bindings.extend(f"reasoning:{item.id.value}@{item.version}" for item in reasoning)
    content = "\x1f".join(bindings)
    digest = hashlib.sha256(
        (
            f"{activity.id.value}@{activity.version}\x1f"
            f"{ranking.id.value}@{ranking.version}\x1f{content}"
        ).encode()
    ).hexdigest()
    return Id(IdKind.RESULT, f"prior-selection:{activity.id.value[:128]}:{digest}")


def _input_provenance(
    ranking: Ranking,
    query: Query,
    retrieval_activity: RetrievalActivity,
    resolved: tuple[ResolvedPrior, ...],
    reasoning: tuple[CompositeAssessment, ...],
) -> set[ProvenanceRef]:
    refs = {
        ranking.provenance,
        ranking.graph_provenance,
        ranking.index.provenance,
        query.provenance,
        retrieval_activity.provenance,
    }
    for resolution in resolved:
        refs.update(
            {
                resolution.retrieval.provenance,
                resolution.retrieval.node_provenance,
                resolution.prior.provenance,
                resolution.prior.context.provenance,
            }
        )
    for assessment in reasoning:
        refs.add(assessment.provenance)
        refs.add(assessment.context.provenance)
        refs.update(result.provenance for result in assessment.results)
        refs.update(result.result.provenance for result in assessment.results)
    return refs


def select_priors(
    ranking: Ranking,
    query: Query,
    retrieval_activity: RetrievalActivity,
    priors: tuple[Candidate, ...],
    reasoning: tuple[CompositeAssessment, ...],
    activity: PriorSelectionActivity,
) -> PriorSelection:
    """Resolve every retrieved entity to exactly one version-pinned claim.

    Missing mappings/records are malformed, a mismatched claim revision is
    stale, and duplicate or conflicting mappings are adversarial.  No score or
    reasoning payload is converted into a novelty relation.
    """

    if not isinstance(ranking, Ranking):
        raise MalformedInputError("select_priors ranking must be a Ranking")
    if not isinstance(query, Query):
        raise MalformedInputError("select_priors query must be a Query")
    if not isinstance(retrieval_activity, RetrievalActivity):
        raise MalformedInputError(
            "select_priors retrieval_activity must be a RetrievalActivity"
        )
    if not isinstance(priors, tuple) or not all(
        isinstance(item, Candidate) for item in priors
    ):
        raise MalformedInputError("select_priors priors must be Candidate values")
    if not isinstance(reasoning, tuple) or not all(
        isinstance(item, CompositeAssessment) for item in reasoning
    ):
        raise MalformedInputError(
            "select_priors reasoning must be CompositeAssessment values"
        )
    if not isinstance(activity, PriorSelectionActivity):
        raise MalformedInputError(
            "select_priors activity must be a PriorSelectionActivity"
        )
    if len(priors) > MAX_PRIORS:
        raise ResourceLimitError(f"select_priors exceeds {MAX_PRIORS} priors")
    if len(reasoning) > MAX_REASONING_RESULTS:
        raise ResourceLimitError(
            f"select_priors exceeds {MAX_REASONING_RESULTS} reasoning results"
        )

    by_id: dict[Id, Candidate] = {}
    for supplied_prior in priors:
        if supplied_prior.id in by_id:
            raise AdversarialInputError(
                "conflicting or duplicate claim records make resolution ambiguous"
            )
        by_id[supplied_prior.id] = supplied_prior

    resolved_items: list[ResolvedPrior] = []
    seen_entities: set[Id] = set()
    for recalled in ranking.candidates:
        entity = recalled.entity
        entity_version = recalled.entity_version
        if entity is None or entity_version is None:
            raise MalformedInputError(
                "retrieval candidate has no version-pinned entity mapping"
            )
        if entity.kind is not IdKind.CLAIM:
            raise MalformedInputError(
                "novelty prior selection requires CLAIM-kind entity mappings"
            )
        if entity in seen_entities:
            raise AdversarialInputError(
                "multiple recalled nodes map to the same claim identity"
            )
        seen_entities.add(entity)
        mapped_prior = by_id.get(entity)
        if mapped_prior is None:
            raise MalformedInputError(
                f"no claim record supplied for retrieved entity {entity.value!r}"
            )
        if mapped_prior.claim_version != entity_version:
            raise StaleVersionError(
                f"claim {entity.value!r} is not the retrieved entity revision"
            )
        resolved_items.append(ResolvedPrior(retrieval=recalled, prior=mapped_prior))

    if set(by_id) != seen_entities:
        raise MalformedInputError(
            "supplied priors must exactly match the retrieved entity set"
        )
    resolved = tuple(resolved_items)
    if activity.provenance in _input_provenance(
        ranking, query, retrieval_activity, resolved, reasoning
    ):
        raise MalformedInputError(
            "prior-selection activity provenance must be distinct from all inputs"
        )

    return PriorSelection(
        id=_selection_id(activity, ranking, resolved, reasoning),
        ranking=ranking,
        query=query,
        retrieval_activity=retrieval_activity,
        resolved=resolved,
        reasoning=reasoning,
        coverage=_coverage(ranking),
        activity=activity.id,
        method=activity.method,
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=activity.uncertainty,
    )
