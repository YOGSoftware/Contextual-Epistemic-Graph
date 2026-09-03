"""Authorized, auditable validation workflow commands.

The v1 aggregation baseline is deliberately conservative: only a quorum of
unanimous, independent reviews produces a procedural support/reject state.
Disagreement remains ``CONTESTED`` and inadequate/all-abstaining panels remain
``ABSTAIN``. No state is a truth verdict.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from typing import Any

from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    ResourceLimitError,
    StaleVersionError,
)
from evidence import DependenceAssessment, Evidence, EvidenceAssessment
from novelty import Candidate, NoveltyAssessment
from provenance import AgentRef, ProvenanceAnchor
from reasoning import CompositeAssessment

from .domain import (
    MAX_ITEMS,
    MAX_REVIEWERS,
    AggregationPolicy,
    Appeal,
    AppealGround,
    Assignment,
    AssignmentStatus,
    ConflictKind,
    Outcome,
    OutcomeStatus,
    PreScreenStatus,
    Review,
    ReviewVerdict,
    RevisionRef,
    Submission,
    ValidationAction,
    WorkflowActivity,
    derive_dissent,
    derive_outcome_status,
    derive_pre_screen_flags,
)
from .errors import AuthorizationError, InvalidTransitionError
from .ports import AuthorizationPort, ProvenanceResolver
from .uncertainty import Uncertainty

__all__ = [
    "aggregate",
    "assign",
    "file_appeal",
    "record_review",
    "reevaluate",
    "submit",
]


def _digest(prefix: str, *parts: object, kind: IdKind) -> Id:
    value = hashlib.sha256(repr(parts).encode("utf-8")).hexdigest()
    return Id(kind, f"validation-{prefix}:{value}")


def _require_activity(activity: WorkflowActivity, action: ValidationAction) -> None:
    if not isinstance(activity, WorkflowActivity):
        raise MalformedInputError("activity must be a WorkflowActivity")
    if activity.action is not action:
        raise InvalidTransitionError(
            f"{action.value} requires a matching workflow activity"
        )


def _authorize(
    authority: AuthorizationPort,
    activity: WorkflowActivity,
    subject: Id,
) -> None:
    allows = getattr(authority, "allows", None)
    if not callable(allows):
        raise MalformedInputError("authority must implement AuthorizationPort")
    decision = allows(activity.actor, activity.action, subject)
    if not isinstance(decision, bool):
        raise MalformedInputError("authorization decisions must be bool")
    if not decision:
        raise AuthorizationError(
            f"actor {activity.actor.agent} is not authorized for {activity.action.value}"
        )


def _resolve(
    resolver: ProvenanceResolver,
    refs: Iterable[ProvenanceRef],
) -> tuple[ProvenanceRef, ...]:
    unique = tuple(dict.fromkeys(refs))
    latest_anchor = getattr(resolver, "latest_anchor", None)
    if not callable(latest_anchor):
        raise MalformedInputError("provenance must implement ProvenanceResolver")
    for reference in unique:
        if not isinstance(reference, ProvenanceRef):
            raise MissingProvenanceError("workflow input has malformed provenance")
        anchor = latest_anchor(reference.record)
        if anchor is None:
            raise MissingProvenanceError(
                f"unresolved provenance anchor: {reference.record}"
            )
        if not isinstance(anchor, ProvenanceAnchor) or anchor.id != reference.record:
            raise MalformedInputError("provenance resolver returned the wrong anchor")
    return unique


def _input_refs_for_submission(
    candidate: Candidate,
    novelty: NoveltyAssessment,
    evidence: tuple[Evidence, ...],
    evidence_assessments: tuple[EvidenceAssessment, ...],
    dependence: DependenceAssessment | None,
    reasoning: tuple[CompositeAssessment, ...],
    authors: tuple[AgentRef, ...],
) -> tuple[ProvenanceRef, ...]:
    def append_context_refs(refs: list[ProvenanceRef], context: Any) -> None:
        refs.append(context.provenance)
        for dimension in context.dimensions:
            refs.append(dimension.property.provenance)
            if dimension.definition is not None:
                refs.append(dimension.definition.term.provenance)

    refs: list[ProvenanceRef] = [
        candidate.provenance,
        novelty.provenance,
    ]
    append_context_refs(refs, candidate.context)
    for comparison in novelty.comparisons:
        refs.extend((comparison.provenance, comparison.context_comparison.provenance))
    selection = novelty.prior_selection
    if selection is not None:
        refs.extend(
            (
                selection.provenance,
                selection.ranking.provenance,
                selection.ranking.graph_provenance,
                selection.ranking.index.provenance,
                selection.query.provenance,
                selection.retrieval_activity.provenance,
            )
        )
        for resolution in selection.resolved:
            refs.extend(
                (
                    resolution.retrieval.provenance,
                    resolution.retrieval.node_provenance,
                    resolution.prior.provenance,
                )
            )
            append_context_refs(refs, resolution.prior.context)
        for assessment in selection.reasoning:
            refs.append(assessment.provenance)
            append_context_refs(refs, assessment.context)
            for result in assessment.results:
                refs.extend((result.provenance, result.result.provenance))
    refs.extend(item.provenance for item in evidence)
    refs.extend(item.provenance for item in evidence_assessments)
    if dependence is not None:
        refs.append(dependence.provenance)
    for item in reasoning:
        refs.extend((item.provenance, item.context.provenance))
        refs.extend(result.provenance for result in item.results)
    refs.extend(author.provenance for author in authors)
    return tuple(refs)


def _prepare(
    *,
    activity: WorkflowActivity,
    action: ValidationAction,
    subject: Id,
    authority: AuthorizationPort,
    resolver: ProvenanceResolver,
    input_refs: Iterable[ProvenanceRef],
    agents: Iterable[AgentRef] = (),
) -> None:
    _require_activity(activity, action)
    _authorize(authority, activity, subject)
    inputs = tuple(input_refs)
    _resolve(
        resolver,
        (activity.provenance, activity.actor.provenance, *inputs),
    )
    if activity.provenance in inputs:
        raise MalformedInputError(
            "workflow activity provenance must be distinct from every input"
        )
    for agent in (activity.actor, *tuple(agents)):
        resolve_agent = getattr(resolver, "agent", None)
        if not callable(resolve_agent):
            raise MalformedInputError("provenance must resolve exact agent revisions")
        recorded = resolve_agent(agent.id, agent.version)
        if recorded is None:
            raise MissingProvenanceError(
                f"unrecorded agent revision: {agent.id}@{agent.version}"
            )
        if recorded != agent:
            raise MalformedInputError(
                f"agent revision does not match lineage: {agent.id}@{agent.version}"
            )


def submit(
    candidate: Candidate,
    novelty: NoveltyAssessment,
    evidence: tuple[Evidence, ...],
    evidence_assessments: tuple[EvidenceAssessment, ...],
    dependence: DependenceAssessment | None,
    reasoning: tuple[CompositeAssessment, ...],
    authors: tuple[AgentRef, ...],
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Submission:
    """Create an immutable submission and deterministic pre-screen flags."""

    if not isinstance(candidate, Candidate):
        raise MalformedInputError("candidate must be a novelty Candidate")
    if not isinstance(novelty, NoveltyAssessment):
        raise MalformedInputError("novelty must be a NoveltyAssessment")
    if not isinstance(evidence, tuple) or not all(
        isinstance(item, Evidence) for item in evidence
    ):
        raise MalformedInputError("evidence must be Evidence values")
    if not isinstance(evidence_assessments, tuple) or not all(
        isinstance(item, EvidenceAssessment) for item in evidence_assessments
    ):
        raise MalformedInputError(
            "evidence_assessments must be EvidenceAssessment values"
        )
    if dependence is not None and not isinstance(dependence, DependenceAssessment):
        raise MalformedInputError("dependence must be DependenceAssessment or None")
    if not isinstance(reasoning, tuple) or not all(
        isinstance(item, CompositeAssessment) for item in reasoning
    ):
        raise MalformedInputError("reasoning must be CompositeAssessment values")
    if not isinstance(authors, tuple) or not all(
        isinstance(item, AgentRef) for item in authors
    ):
        raise MalformedInputError("authors must be AgentRef values")
    if len(evidence) > MAX_ITEMS:
        raise ResourceLimitError(f"submission exceeds {MAX_ITEMS} evidence items")
    if len(evidence_assessments) > MAX_ITEMS:
        raise ResourceLimitError(f"submission exceeds {MAX_ITEMS} evidence assessments")
    if len(reasoning) > MAX_ITEMS:
        raise ResourceLimitError(f"submission exceeds {MAX_ITEMS} reasoning items")
    if len(authors) > MAX_REVIEWERS:
        raise ResourceLimitError(f"submission exceeds {MAX_REVIEWERS} authors")
    input_refs = _input_refs_for_submission(
        candidate,
        novelty,
        evidence,
        evidence_assessments,
        dependence,
        reasoning,
        authors,
    )
    _prepare(
        activity=activity,
        action=ValidationAction.SUBMIT,
        subject=candidate.id,
        authority=authority,
        resolver=provenance,
        input_refs=input_refs,
        agents=authors,
    )
    flags = derive_pre_screen_flags(
        novelty, evidence_assessments, dependence, reasoning
    )
    return Submission(
        id=_digest(
            "submission",
            activity.id,
            activity.version,
            candidate.id,
            candidate.claim_version,
            novelty.id,
            novelty.version,
            tuple((item.id, item.version) for item in evidence),
            tuple((item.id, item.version) for item in evidence_assessments),
            ((dependence.id, dependence.version) if dependence is not None else None),
            tuple((item.id, item.version) for item in reasoning),
            tuple((item.id, item.version) for item in authors),
            kind=IdKind.PROPOSAL,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=(
            Uncertainty("machine pre-screen flags require human review")
            if flags
            else None
        ),
        candidate=candidate,
        novelty=novelty,
        evidence=evidence,
        evidence_assessments=evidence_assessments,
        dependence=dependence,
        reasoning=reasoning,
        authors=authors,
        flags=flags,
        status=PreScreenStatus.FLAGGED if flags else PreScreenStatus.CLEAR,
        activity=activity.id,
        method=activity.method,
    )


def assign(
    submission: Submission,
    reviewer: AgentRef,
    conflicts: tuple[ConflictKind, ...],
    independence_attested: bool,
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Assignment:
    """Record an eligible or explicitly excluded reviewer assignment."""

    if not isinstance(submission, Submission):
        raise MalformedInputError("submission must be a Submission")
    if not isinstance(reviewer, AgentRef):
        raise MalformedInputError("reviewer must be an AgentRef")
    if not isinstance(conflicts, tuple) or not all(
        isinstance(item, ConflictKind) for item in conflicts
    ):
        raise MalformedInputError("conflicts must contain ConflictKind values")
    if not isinstance(independence_attested, bool):
        raise MalformedInputError("independence_attested must be a bool")
    _prepare(
        activity=activity,
        action=ValidationAction.ASSIGN,
        subject=submission.id,
        authority=authority,
        resolver=provenance,
        input_refs=(submission.provenance, reviewer.provenance),
        agents=(reviewer,),
    )
    normalized = list(dict.fromkeys(conflicts))
    if reviewer.agent in {author.agent for author in submission.authors}:
        normalized.insert(0, ConflictKind.AUTHOR)
    normalized_conflicts = tuple(dict.fromkeys(normalized))
    status = (
        AssignmentStatus.ELIGIBLE
        if not normalized_conflicts and independence_attested
        else AssignmentStatus.EXCLUDED
    )
    return Assignment(
        id=_digest(
            "assignment",
            activity.id,
            activity.version,
            submission.id,
            submission.version,
            reviewer.id,
            reviewer.version,
            kind=IdKind.RESULT,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=(
            Uncertainty("reviewer excluded by conflict/independence screening")
            if status is AssignmentStatus.EXCLUDED
            else None
        ),
        submission=RevisionRef(submission.id, submission.version),
        reviewer=reviewer,
        conflicts=normalized_conflicts,
        independence_attested=independence_attested,
        status=status,
        activity=activity.id,
        method=activity.method,
    )


def record_review(
    submission: Submission,
    assignment: Assignment,
    verdict: ReviewVerdict,
    rationale: str,
    confidence: float | None,
    expertise: tuple[Id, ...],
    evidence_considered: tuple[RevisionRef, ...],
    reasoning_considered: tuple[RevisionRef, ...],
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Review:
    """Record one independent review without modifying the submission."""

    if not isinstance(submission, Submission):
        raise MalformedInputError("submission must be a Submission")
    if not isinstance(assignment, Assignment):
        raise MalformedInputError("assignment must be an Assignment")
    _require_activity(activity, ValidationAction.REVIEW)
    if assignment.status is not AssignmentStatus.ELIGIBLE:
        raise InvalidTransitionError("excluded assignments cannot submit reviews")
    for owner, refs in (
        ("evidence_considered", evidence_considered),
        ("reasoning_considered", reasoning_considered),
    ):
        if not isinstance(refs, tuple) or not all(
            isinstance(item, RevisionRef) for item in refs
        ):
            raise MalformedInputError(f"{owner} must contain RevisionRef values")
    if len(evidence_considered) > MAX_ITEMS or len(reasoning_considered) > MAX_ITEMS:
        raise ResourceLimitError(f"review exceeds {MAX_ITEMS} referenced inputs")
    if activity.actor != assignment.reviewer:
        raise AuthorizationError("review activity actor must be the assigned reviewer")
    _prepare(
        activity=activity,
        action=ValidationAction.REVIEW,
        subject=submission.id,
        authority=authority,
        resolver=provenance,
        input_refs=(
            submission.provenance,
            assignment.provenance,
            assignment.reviewer.provenance,
        ),
        agents=(assignment.reviewer,),
    )
    expected_submission = RevisionRef(submission.id, submission.version)
    if assignment.submission != expected_submission:
        raise InvalidTransitionError("assignment targets another submission revision")
    allowed_evidence = {
        RevisionRef(item.id, item.version) for item in submission.evidence
    }
    allowed_reasoning = {
        RevisionRef(item.id, item.version) for item in submission.reasoning
    }
    if any(item not in allowed_evidence for item in evidence_considered):
        raise InvalidTransitionError("review names evidence outside the submission")
    if any(item not in allowed_reasoning for item in reasoning_considered):
        raise InvalidTransitionError("review names reasoning outside the submission")
    uncertainty = (
        Uncertainty("reviewer abstained; rationale records the unresolved issue")
        if verdict is ReviewVerdict.ABSTAIN
        else None
    )
    return Review(
        id=_digest(
            "review",
            activity.id,
            activity.version,
            assignment.id,
            assignment.version,
            kind=IdKind.REVIEW,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=uncertainty,
        submission=expected_submission,
        assignment=assignment,
        reviewer=assignment.reviewer,
        verdict=verdict,
        rationale=rationale,
        confidence=confidence,
        expertise=expertise,
        evidence_considered=evidence_considered,
        reasoning_considered=reasoning_considered,
        activity=activity.id,
        method=activity.method,
    )


def _outcome_uncertainty(
    status: OutcomeStatus, count: int, quorum: int
) -> Uncertainty | None:
    if status is OutcomeStatus.CONTESTED:
        return Uncertainty("reviewers disagree or at least one reviewer abstained")
    if status is OutcomeStatus.ABSTAIN:
        reason = (
            f"only {count} eligible reviews were supplied for quorum {quorum}"
            if count < quorum
            else "all eligible reviewers abstained"
        )
        return Uncertainty(reason)
    return None


def _build_outcome(
    submission: Submission,
    reviews: tuple[Review, ...],
    policy: AggregationPolicy,
    activity: WorkflowActivity,
    *,
    prior_outcome: RevisionRef | None = None,
    appeal: RevisionRef | None = None,
) -> Outcome:
    if policy.method_version != activity.version:
        raise InvalidTransitionError(
            "aggregation policy version must match the workflow activity version"
        )
    submission_ref = RevisionRef(submission.id, submission.version)
    if any(review.submission != submission_ref for review in reviews):
        raise InvalidTransitionError("all reviews must target the submission revision")
    if len({review.reviewer.agent for review in reviews}) != len(reviews):
        raise InvalidTransitionError("one reviewer cannot be counted more than once")
    status = derive_outcome_status(reviews, policy)
    return Outcome(
        id=_digest(
            "outcome",
            activity.id,
            activity.version,
            submission.id,
            submission.version,
            tuple((item.id, item.version) for item in reviews),
            prior_outcome,
            appeal,
            kind=IdKind.DECISION,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        uncertainty=_outcome_uncertainty(status, len(reviews), policy.minimum_reviews),
        submission=submission,
        reviews=reviews,
        policy=policy,
        status=status,
        support_count=sum(item.verdict is ReviewVerdict.SUPPORTS for item in reviews),
        reject_count=sum(item.verdict is ReviewVerdict.REJECTS for item in reviews),
        abstain_count=sum(item.verdict is ReviewVerdict.ABSTAIN for item in reviews),
        dissent=derive_dissent(reviews, status),
        activity=activity.id,
        method=activity.method,
        prior_outcome=prior_outcome,
        appeal=appeal,
    )


def aggregate(
    submission: Submission,
    reviews: tuple[Review, ...],
    policy: AggregationPolicy,
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Outcome:
    """Aggregate without majority voting or semantic score collapse."""

    if not isinstance(submission, Submission):
        raise MalformedInputError("submission must be a Submission")
    if not isinstance(reviews, tuple) or not all(
        isinstance(item, Review) for item in reviews
    ):
        raise MalformedInputError("reviews must contain Review values")
    if not isinstance(policy, AggregationPolicy):
        raise MalformedInputError("policy must be an AggregationPolicy")
    if len(reviews) > MAX_REVIEWERS:
        raise ResourceLimitError(f"aggregation exceeds {MAX_REVIEWERS} reviews")
    _prepare(
        activity=activity,
        action=ValidationAction.AGGREGATE,
        subject=submission.id,
        authority=authority,
        resolver=provenance,
        input_refs=(submission.provenance, *(item.provenance for item in reviews)),
    )
    return _build_outcome(submission, reviews, policy, activity)


def file_appeal(
    outcome: Outcome,
    appellant: AgentRef,
    ground: AppealGround,
    challenged_evidence: tuple[RevisionRef, ...],
    challenged_reviews: tuple[RevisionRef, ...],
    statement: str,
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Appeal:
    """Append an appeal naming challenged evidence and/or procedure."""

    if not isinstance(outcome, Outcome):
        raise MalformedInputError("outcome must be an Outcome")
    if not isinstance(appellant, AgentRef):
        raise MalformedInputError("appellant must be an AgentRef")
    _require_activity(activity, ValidationAction.APPEAL)
    if not isinstance(ground, AppealGround):
        raise MalformedInputError("ground must be an AppealGround")
    for owner, refs in (
        ("challenged_evidence", challenged_evidence),
        ("challenged_reviews", challenged_reviews),
    ):
        if not isinstance(refs, tuple) or not all(
            isinstance(item, RevisionRef) for item in refs
        ):
            raise MalformedInputError(f"{owner} must contain RevisionRef values")
        if len(refs) > MAX_ITEMS:
            raise ResourceLimitError(f"{owner} exceeds {MAX_ITEMS} items")
    if activity.actor != appellant:
        raise AuthorizationError("appeal activity actor must be the appellant")
    _prepare(
        activity=activity,
        action=ValidationAction.APPEAL,
        subject=outcome.id,
        authority=authority,
        resolver=provenance,
        input_refs=(outcome.provenance, appellant.provenance),
        agents=(appellant,),
    )
    allowed_evidence = {
        RevisionRef(item.id, item.version) for item in outcome.submission.evidence
    }
    allowed_reviews = {RevisionRef(item.id, item.version) for item in outcome.reviews}
    if any(item not in allowed_evidence for item in challenged_evidence):
        raise InvalidTransitionError("appeal names evidence outside the outcome")
    if any(item not in allowed_reviews for item in challenged_reviews):
        raise InvalidTransitionError("appeal names reviews outside the outcome")
    return Appeal(
        id=_digest(
            "appeal",
            activity.id,
            activity.version,
            outcome.id,
            outcome.version,
            kind=IdKind.PROPOSAL,
        ),
        version=activity.version,
        provenance=activity.provenance,
        timestamp=activity.timestamp,
        outcome=RevisionRef(outcome.id, outcome.version),
        submission=RevisionRef(outcome.submission.id, outcome.submission.version),
        appellant=appellant,
        ground=ground,
        challenged_evidence=challenged_evidence,
        challenged_reviews=challenged_reviews,
        statement=statement,
        activity=activity.id,
        method=activity.method,
    )


def reevaluate(
    prior_outcome: Outcome,
    appeal: Appeal,
    reviews: tuple[Review, ...],
    policy: AggregationPolicy,
    activity: WorkflowActivity,
    *,
    authority: AuthorizationPort,
    provenance: ProvenanceResolver,
) -> Outcome:
    """Produce a new outcome from a fresh panel; never overwrite the old one."""

    if not isinstance(prior_outcome, Outcome):
        raise MalformedInputError("prior_outcome must be an Outcome")
    if not isinstance(appeal, Appeal):
        raise MalformedInputError("appeal must be an Appeal")
    if (
        not isinstance(reviews, tuple)
        or not reviews
        or not all(isinstance(item, Review) for item in reviews)
    ):
        raise MalformedInputError("re-evaluation requires Review values")
    if not isinstance(policy, AggregationPolicy):
        raise MalformedInputError("policy must be an AggregationPolicy")
    _require_activity(activity, ValidationAction.REEVALUATE)
    if appeal.outcome != RevisionRef(prior_outcome.id, prior_outcome.version):
        raise InvalidTransitionError("appeal does not target the prior outcome")
    if appeal.submission != RevisionRef(
        prior_outcome.submission.id, prior_outcome.submission.version
    ):
        raise InvalidTransitionError("appeal does not target the prior submission")
    if activity.version <= prior_outcome.version:
        raise StaleVersionError("re-evaluation must use a newer workflow version")
    previous_reviewers = {item.reviewer.agent for item in prior_outcome.reviews}
    if any(item.reviewer.agent in previous_reviewers for item in reviews):
        raise InvalidTransitionError("re-evaluation requires fresh reviewers")
    _prepare(
        activity=activity,
        action=ValidationAction.REEVALUATE,
        subject=prior_outcome.id,
        authority=authority,
        resolver=provenance,
        input_refs=(
            prior_outcome.provenance,
            appeal.provenance,
            *(item.provenance for item in reviews),
        ),
    )
    return _build_outcome(
        prior_outcome.submission,
        reviews,
        policy,
        activity,
        prior_outcome=RevisionRef(prior_outcome.id, prior_outcome.version),
        appeal=RevisionRef(appeal.id, appeal.version),
    )
