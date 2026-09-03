"""Immutable records for the human validation workflow.

These records represent procedural review, not truth. Full upstream inputs are
retained on :class:`Submission`, and exact revision references connect later
transitions without permitting silent overwrite.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from core import (
    Id,
    IdKind,
    MalformedInputError,
    ResourceLimitError,
    Version,
)
from evidence import DependenceAssessment, Evidence, EvidenceAssessment
from novelty import Candidate, NoveltyAssessment, NoveltyClass
from provenance import AgentRef
from reasoning import CompositeAssessment, CompositeStatus

from ._validation import validate_text
from .object import ValidationObject

__all__ = [
    "AggregationPolicy",
    "Appeal",
    "AppealGround",
    "Assignment",
    "AssignmentStatus",
    "ConflictKind",
    "Outcome",
    "OutcomeStatus",
    "PreScreenFlag",
    "PreScreenStatus",
    "Review",
    "ReviewVerdict",
    "RevisionRef",
    "Submission",
    "ValidationAction",
    "WorkflowActivity",
]

MAX_METHOD_LENGTH = 256
MAX_TEXT_LENGTH = 8_192
MAX_ITEMS = 1_024
MAX_REVIEWERS = 256


class ValidationAction(Enum):
    SUBMIT = "submit"
    ASSIGN = "assign"
    REVIEW = "review"
    AGGREGATE = "aggregate"
    APPEAL = "appeal"
    REEVALUATE = "reevaluate"


class PreScreenFlag(Enum):
    NOVELTY_ABSTAINED = "novelty_abstained"
    NO_EVIDENCE = "no_evidence"
    EVIDENCE_UNKNOWN = "evidence_unknown"
    MISSING_DEPENDENCE_ASSESSMENT = "missing_dependence_assessment"
    DEPENDENCE_UNDERSPECIFIED = "dependence_underspecified"
    DEPENDENT_EVIDENCE = "dependent_evidence"
    NO_REASONING = "no_reasoning"
    REASONING_PARTIAL = "reasoning_partial"


class PreScreenStatus(Enum):
    CLEAR = "clear"
    FLAGGED = "flagged"


class ConflictKind(Enum):
    AUTHOR = "author"
    EMPLOYMENT = "employment"
    COLLABORATION = "collaboration"
    FINANCIAL = "financial"
    OTHER = "other"


class AssignmentStatus(Enum):
    ELIGIBLE = "eligible"
    EXCLUDED = "excluded"


class ReviewVerdict(Enum):
    SUPPORTS = "supports"
    REJECTS = "rejects"
    ABSTAIN = "abstain"


class OutcomeStatus(Enum):
    PROCEDURALLY_SUPPORTED = "procedurally_supported"
    PROCEDURALLY_REJECTED = "procedurally_rejected"
    CONTESTED = "contested"
    ABSTAIN = "abstain"


class AppealGround(Enum):
    EVIDENCE = "evidence"
    PROCEDURE = "procedure"
    BOTH = "both"


@dataclass(frozen=True)
class RevisionRef:
    id: Id
    version: Version

    def __post_init__(self) -> None:
        if not isinstance(self.id, Id):
            raise MalformedInputError("RevisionRef.id must be an Id")
        if not isinstance(self.version, Version):
            raise MalformedInputError("RevisionRef.version must be a Version")


@dataclass(frozen=True)
class AggregationPolicy:
    """Explicit caller-selected policy for the conservative v1 aggregator.

    The v1 method recognizes only unanimity. ``minimum_reviews`` is explicit so
    the module does not silently guess a quorum.
    """

    method_version: Version
    minimum_reviews: int

    def __post_init__(self) -> None:
        if not isinstance(self.method_version, Version):
            raise MalformedInputError(
                "AggregationPolicy.method_version must be a Version"
            )
        if (
            isinstance(self.minimum_reviews, bool)
            or not isinstance(self.minimum_reviews, int)
            or self.minimum_reviews < 1
        ):
            raise MalformedInputError(
                "AggregationPolicy.minimum_reviews must be a positive int"
            )
        if self.minimum_reviews > MAX_REVIEWERS:
            raise ResourceLimitError(
                f"AggregationPolicy exceeds {MAX_REVIEWERS} reviewers"
            )


@dataclass(frozen=True, kw_only=True)
class WorkflowActivity(ValidationObject):
    action: ValidationAction
    method: str
    actor: AgentRef

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.ACTIVITY:
            raise MalformedInputError("WorkflowActivity.id must be ACTIVITY-kind")
        if not isinstance(self.action, ValidationAction):
            raise MalformedInputError(
                "WorkflowActivity.action must be a ValidationAction"
            )
        validate_text(
            self.method,
            owner="WorkflowActivity.method",
            limit=MAX_METHOD_LENGTH,
        )
        if not isinstance(self.actor, AgentRef):
            raise MalformedInputError("WorkflowActivity.actor must be an AgentRef")
        if self.provenance == self.actor.provenance:
            raise MalformedInputError(
                "workflow activity provenance must be distinct from actor provenance"
            )


def _unique_revisions(values: tuple[object, ...], *, owner: str) -> None:
    keys = tuple((value.id, value.version) for value in values)  # type: ignore[attr-defined]
    if len(set(keys)) != len(keys):
        raise MalformedInputError(f"{owner} must contain unique exact revisions")


def derive_pre_screen_flags(
    novelty: NoveltyAssessment,
    evidence_assessments: tuple[EvidenceAssessment, ...],
    dependence: DependenceAssessment | None,
    reasoning: tuple[CompositeAssessment, ...],
) -> tuple[PreScreenFlag, ...]:
    from evidence import DependenceRelation, EvidenceBearing

    flags: list[PreScreenFlag] = []
    if novelty.classification is NoveltyClass.ABSTAIN:
        flags.append(PreScreenFlag.NOVELTY_ABSTAINED)
    if not evidence_assessments:
        flags.append(PreScreenFlag.NO_EVIDENCE)
    if any(item.bearing is EvidenceBearing.UNKNOWN for item in evidence_assessments):
        flags.append(PreScreenFlag.EVIDENCE_UNKNOWN)
    if evidence_assessments and dependence is None:
        flags.append(PreScreenFlag.MISSING_DEPENDENCE_ASSESSMENT)
    elif dependence is not None:
        if dependence.relation is DependenceRelation.UNDERSPECIFIED:
            flags.append(PreScreenFlag.DEPENDENCE_UNDERSPECIFIED)
        elif dependence.relation is DependenceRelation.DEPENDENT:
            flags.append(PreScreenFlag.DEPENDENT_EVIDENCE)
    if not reasoning:
        flags.append(PreScreenFlag.NO_REASONING)
    if any(item.status is CompositeStatus.PARTIAL for item in reasoning):
        flags.append(PreScreenFlag.REASONING_PARTIAL)
    return tuple(flags)


@dataclass(frozen=True, kw_only=True)
class Submission(ValidationObject):
    candidate: Candidate
    novelty: NoveltyAssessment
    evidence: tuple[Evidence, ...]
    evidence_assessments: tuple[EvidenceAssessment, ...]
    dependence: DependenceAssessment | None
    reasoning: tuple[CompositeAssessment, ...]
    authors: tuple[AgentRef, ...]
    flags: tuple[PreScreenFlag, ...]
    status: PreScreenStatus
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("Submission.id must be PROPOSAL-kind")
        if not isinstance(self.candidate, Candidate):
            raise MalformedInputError("Submission.candidate must be a Candidate")
        if not isinstance(self.novelty, NoveltyAssessment):
            raise MalformedInputError("Submission.novelty must be a NoveltyAssessment")
        if (
            self.novelty.candidate != self.candidate.id
            or self.novelty.candidate_version != self.candidate.claim_version
        ):
            raise MalformedInputError(
                "Submission novelty must assess the exact candidate revision"
            )
        if not isinstance(self.evidence, tuple) or not all(
            isinstance(item, Evidence) for item in self.evidence
        ):
            raise MalformedInputError("Submission.evidence must be Evidence values")
        if len(self.evidence) > MAX_ITEMS:
            raise ResourceLimitError(f"Submission exceeds {MAX_ITEMS} evidence items")
        _unique_revisions(self.evidence, owner="Submission.evidence")
        if any(item.claim != self.candidate.id for item in self.evidence):
            raise MalformedInputError(
                "Submission evidence must bear on the candidate claim"
            )
        if not isinstance(self.evidence_assessments, tuple) or not all(
            isinstance(item, EvidenceAssessment) for item in self.evidence_assessments
        ):
            raise MalformedInputError(
                "Submission.evidence_assessments must be EvidenceAssessment values"
            )
        if len(self.evidence_assessments) > MAX_ITEMS:
            raise ResourceLimitError(
                f"Submission exceeds {MAX_ITEMS} evidence assessments"
            )
        _unique_revisions(
            self.evidence_assessments, owner="Submission.evidence_assessments"
        )
        expected_assessments = tuple((item.id, item.version) for item in self.evidence)
        actual_assessments = tuple(
            (item.evidence, item.evidence_version) for item in self.evidence_assessments
        )
        if set(actual_assessments) != set(expected_assessments) or len(
            actual_assessments
        ) != len(expected_assessments):
            raise MalformedInputError(
                "Submission evidence assessments must cover exact evidence revisions"
            )
        if self.dependence is not None and not isinstance(
            self.dependence, DependenceAssessment
        ):
            raise MalformedInputError(
                "Submission.dependence must be DependenceAssessment or None"
            )
        if self.dependence is not None:
            expected = tuple((item.id, item.version) for item in self.evidence)
            actual = tuple(zip(self.dependence.items, self.dependence.item_versions))
            if set(actual) != set(expected) or len(actual) != len(expected):
                raise MalformedInputError(
                    "Submission dependence must cover exactly the evidence revisions"
                )
        if not isinstance(self.reasoning, tuple) or not all(
            isinstance(item, CompositeAssessment) for item in self.reasoning
        ):
            raise MalformedInputError(
                "Submission.reasoning must be CompositeAssessment values"
            )
        if len(self.reasoning) > MAX_ITEMS:
            raise ResourceLimitError(
                f"Submission exceeds {MAX_ITEMS} reasoning assessments"
            )
        _unique_revisions(self.reasoning, owner="Submission.reasoning")
        if any(
            item.target != self.candidate.id
            or item.target_version != self.candidate.claim_version
            or item.context != self.candidate.context
            for item in self.reasoning
        ):
            raise MalformedInputError(
                "Submission reasoning must preserve candidate revision and context"
            )
        if (
            not isinstance(self.authors, tuple)
            or not self.authors
            or not all(isinstance(item, AgentRef) for item in self.authors)
        ):
            raise MalformedInputError(
                "Submission.authors must be non-empty AgentRef values"
            )
        if len(self.authors) > MAX_REVIEWERS:
            raise ResourceLimitError(f"Submission exceeds {MAX_REVIEWERS} authors")
        if len({item.agent for item in self.authors}) != len(self.authors):
            raise MalformedInputError("Submission authors must be unique agents")
        expected_flags = derive_pre_screen_flags(
            self.novelty,
            self.evidence_assessments,
            self.dependence,
            self.reasoning,
        )
        if self.flags != expected_flags:
            raise MalformedInputError(
                "Submission.flags must be deterministically derived"
            )
        expected_status = (
            PreScreenStatus.FLAGGED if self.flags else PreScreenStatus.CLEAR
        )
        if self.status is not expected_status:
            raise MalformedInputError("Submission.status must match its flags")
        _validate_activity_envelope(self)


@dataclass(frozen=True, kw_only=True)
class Assignment(ValidationObject):
    submission: RevisionRef
    reviewer: AgentRef
    conflicts: tuple[ConflictKind, ...]
    independence_attested: bool
    status: AssignmentStatus
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.RESULT:
            raise MalformedInputError("Assignment.id must be RESULT-kind")
        if (
            not isinstance(self.submission, RevisionRef)
            or self.submission.id.kind is not IdKind.PROPOSAL
        ):
            raise MalformedInputError(
                "Assignment.submission must reference a PROPOSAL-kind submission"
            )
        if not isinstance(self.reviewer, AgentRef):
            raise MalformedInputError("Assignment.reviewer must be an AgentRef")
        if not isinstance(self.conflicts, tuple) or not all(
            isinstance(item, ConflictKind) for item in self.conflicts
        ):
            raise MalformedInputError("Assignment.conflicts is malformed")
        if len(set(self.conflicts)) != len(self.conflicts):
            raise MalformedInputError("Assignment.conflicts must be unique")
        if not isinstance(self.independence_attested, bool):
            raise MalformedInputError("Assignment.independence_attested must be a bool")
        expected = (
            AssignmentStatus.ELIGIBLE
            if not self.conflicts and self.independence_attested
            else AssignmentStatus.EXCLUDED
        )
        if self.status is not expected:
            raise MalformedInputError(
                "Assignment.status must reflect conflicts and independence"
            )
        _validate_activity_envelope(self)


@dataclass(frozen=True, kw_only=True)
class Review(ValidationObject):
    submission: RevisionRef
    assignment: Assignment
    reviewer: AgentRef
    verdict: ReviewVerdict
    rationale: str
    confidence: float | None
    expertise: tuple[Id, ...]
    evidence_considered: tuple[RevisionRef, ...]
    reasoning_considered: tuple[RevisionRef, ...]
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.REVIEW:
            raise MalformedInputError("Review.id must be REVIEW-kind")
        if (
            not isinstance(self.submission, RevisionRef)
            or self.submission.id.kind is not IdKind.PROPOSAL
        ):
            raise MalformedInputError("Review.submission must reference a submission")
        if not isinstance(self.assignment, Assignment):
            raise MalformedInputError("Review.assignment must be an Assignment")
        if self.assignment.submission != self.submission:
            raise MalformedInputError("Review assignment must match its submission")
        if self.assignment.status is not AssignmentStatus.ELIGIBLE:
            raise MalformedInputError("Review requires an eligible assignment")
        if (
            not isinstance(self.reviewer, AgentRef)
            or self.reviewer != self.assignment.reviewer
        ):
            raise MalformedInputError("Review reviewer must match the assignment")
        if not isinstance(self.verdict, ReviewVerdict):
            raise MalformedInputError("Review.verdict must be a ReviewVerdict")
        validate_text(self.rationale, owner="Review.rationale", limit=MAX_TEXT_LENGTH)
        if self.confidence is not None and (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not math.isfinite(float(self.confidence))
            or not 0.0 <= float(self.confidence) <= 1.0
        ):
            raise MalformedInputError("Review.confidence must be within [0, 1]")
        if self.verdict is not ReviewVerdict.ABSTAIN and self.confidence is None:
            raise MalformedInputError("non-abstaining reviews require confidence")
        if not isinstance(self.expertise, tuple) or not all(
            isinstance(item, Id)
            and item.kind in (IdKind.ONTOLOGY_TERM, IdKind.ONTOLOGY_CLASS)
            for item in self.expertise
        ):
            raise MalformedInputError(
                "Review.expertise must contain canonical ontology term/class IDs"
            )
        for owner, refs in (
            ("Review.evidence_considered", self.evidence_considered),
            ("Review.reasoning_considered", self.reasoning_considered),
        ):
            if not isinstance(refs, tuple) or not all(
                isinstance(item, RevisionRef) for item in refs
            ):
                raise MalformedInputError(f"{owner} must contain RevisionRef values")
            if len(refs) > MAX_ITEMS:
                raise ResourceLimitError(f"{owner} exceeds {MAX_ITEMS} items")
            if len(set(refs)) != len(refs):
                raise MalformedInputError(f"{owner} must contain unique revisions")
        _validate_activity_envelope(self)


@dataclass(frozen=True, kw_only=True)
class Outcome(ValidationObject):
    submission: Submission
    reviews: tuple[Review, ...]
    policy: AggregationPolicy
    status: OutcomeStatus
    support_count: int
    reject_count: int
    abstain_count: int
    dissent: tuple[RevisionRef, ...]
    activity: Id
    method: str
    prior_outcome: RevisionRef | None = None
    appeal: RevisionRef | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.DECISION:
            raise MalformedInputError("Outcome.id must be DECISION-kind")
        if not isinstance(self.submission, Submission):
            raise MalformedInputError("Outcome.submission must be a Submission")
        if not isinstance(self.reviews, tuple) or not all(
            isinstance(item, Review) for item in self.reviews
        ):
            raise MalformedInputError("Outcome.reviews must contain Review values")
        if len(self.reviews) > MAX_REVIEWERS:
            raise ResourceLimitError(f"Outcome exceeds {MAX_REVIEWERS} reviews")
        _unique_revisions(self.reviews, owner="Outcome.reviews")
        submission_ref = RevisionRef(self.submission.id, self.submission.version)
        if any(item.submission != submission_ref for item in self.reviews):
            raise MalformedInputError("Outcome reviews must match the submission")
        if len({item.reviewer.agent for item in self.reviews}) != len(self.reviews):
            raise MalformedInputError("Outcome reviews must use distinct reviewers")
        if not isinstance(self.policy, AggregationPolicy):
            raise MalformedInputError("Outcome.policy must be AggregationPolicy")
        if self.policy.method_version != self.version:
            raise MalformedInputError(
                "Outcome policy version must match the outcome method version"
            )
        expected_counts = (
            sum(item.verdict is ReviewVerdict.SUPPORTS for item in self.reviews),
            sum(item.verdict is ReviewVerdict.REJECTS for item in self.reviews),
            sum(item.verdict is ReviewVerdict.ABSTAIN for item in self.reviews),
        )
        if (
            self.support_count,
            self.reject_count,
            self.abstain_count,
        ) != expected_counts:
            raise MalformedInputError(
                "Outcome counts must preserve the review distribution"
            )
        if not isinstance(self.status, OutcomeStatus):
            raise MalformedInputError("Outcome.status must be an OutcomeStatus")
        if self.status is not derive_outcome_status(self.reviews, self.policy):
            raise MalformedInputError(
                "Outcome.status must be deterministically derived"
            )
        expected_dissent = derive_dissent(self.reviews, self.status)
        if self.dissent != expected_dissent:
            raise MalformedInputError(
                "Outcome.dissent must preserve minority/abstention"
            )
        if (
            self.status in (OutcomeStatus.CONTESTED, OutcomeStatus.ABSTAIN)
            and self.uncertainty is None
        ):
            raise MalformedInputError(
                "contested/abstaining outcomes require uncertainty"
            )
        if self.prior_outcome is None and self.appeal is not None:
            raise MalformedInputError("Outcome.appeal requires a prior outcome")
        if self.prior_outcome is not None and self.appeal is None:
            raise MalformedInputError("re-evaluated Outcome requires an appeal")
        _validate_activity_envelope(self)


@dataclass(frozen=True, kw_only=True)
class Appeal(ValidationObject):
    outcome: RevisionRef
    submission: RevisionRef
    appellant: AgentRef
    ground: AppealGround
    challenged_evidence: tuple[RevisionRef, ...]
    challenged_reviews: tuple[RevisionRef, ...]
    statement: str
    activity: Id
    method: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.id.kind is not IdKind.PROPOSAL:
            raise MalformedInputError("Appeal.id must be PROPOSAL-kind")
        if (
            not isinstance(self.outcome, RevisionRef)
            or self.outcome.id.kind is not IdKind.DECISION
        ):
            raise MalformedInputError("Appeal.outcome must reference an Outcome")
        if (
            not isinstance(self.submission, RevisionRef)
            or self.submission.id.kind is not IdKind.PROPOSAL
        ):
            raise MalformedInputError("Appeal.submission must reference a Submission")
        if not isinstance(self.appellant, AgentRef):
            raise MalformedInputError("Appeal.appellant must be an AgentRef")
        if not isinstance(self.ground, AppealGround):
            raise MalformedInputError("Appeal.ground must be an AppealGround")
        for owner, refs in (
            ("Appeal.challenged_evidence", self.challenged_evidence),
            ("Appeal.challenged_reviews", self.challenged_reviews),
        ):
            if not isinstance(refs, tuple) or not all(
                isinstance(item, RevisionRef) for item in refs
            ):
                raise MalformedInputError(f"{owner} must contain RevisionRef values")
            if len(refs) > MAX_ITEMS:
                raise ResourceLimitError(f"{owner} exceeds {MAX_ITEMS} items")
            if len(set(refs)) != len(refs):
                raise MalformedInputError(f"{owner} must contain unique revisions")
        if (
            self.ground in (AppealGround.EVIDENCE, AppealGround.BOTH)
            and not self.challenged_evidence
        ):
            raise MalformedInputError("evidence appeals must name challenged evidence")
        if (
            self.ground in (AppealGround.PROCEDURE, AppealGround.BOTH)
            and not self.challenged_reviews
        ):
            raise MalformedInputError("procedure appeals must name challenged reviews")
        validate_text(self.statement, owner="Appeal.statement", limit=MAX_TEXT_LENGTH)
        _validate_activity_envelope(self)


class _ActivityEnvelope(Protocol):
    @property
    def activity(self) -> Id: ...

    @property
    def method(self) -> str: ...


def _validate_activity_envelope(value: _ActivityEnvelope) -> None:
    activity = value.activity
    method = value.method
    if not isinstance(activity, Id) or activity.kind is not IdKind.ACTIVITY:
        raise MalformedInputError("workflow result activity must be ACTIVITY-kind")
    validate_text(method, owner="workflow result method", limit=MAX_METHOD_LENGTH)


def derive_outcome_status(
    reviews: tuple[Review, ...], policy: AggregationPolicy
) -> OutcomeStatus:
    if len(reviews) < policy.minimum_reviews:
        return OutcomeStatus.ABSTAIN
    verdicts = {review.verdict for review in reviews}
    if verdicts == {ReviewVerdict.SUPPORTS}:
        return OutcomeStatus.PROCEDURALLY_SUPPORTED
    if verdicts == {ReviewVerdict.REJECTS}:
        return OutcomeStatus.PROCEDURALLY_REJECTED
    if verdicts == {ReviewVerdict.ABSTAIN}:
        return OutcomeStatus.ABSTAIN
    return OutcomeStatus.CONTESTED


def derive_dissent(
    reviews: tuple[Review, ...], status: OutcomeStatus
) -> tuple[RevisionRef, ...]:
    if status is OutcomeStatus.PROCEDURALLY_SUPPORTED:
        return tuple(
            RevisionRef(review.id, review.version)
            for review in reviews
            if review.verdict is not ReviewVerdict.SUPPORTS
        )
    if status is OutcomeStatus.PROCEDURALLY_REJECTED:
        return tuple(
            RevisionRef(review.id, review.version)
            for review in reviews
            if review.verdict is not ReviewVerdict.REJECTS
        )
    return tuple(RevisionRef(review.id, review.version) for review in reviews)
