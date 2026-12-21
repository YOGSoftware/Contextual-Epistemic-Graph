"""Replay a completed community panel through CEG's human validation workflow.

The caller owns participant authentication, assignment, conflict screening and
the durable event log. This module takes only the pinned claim and its lineage,
its author and the two independent reviews. It has no access to rewards.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta

from core import (
    Id,
    IdKind,
    MalformedInputError,
    MissingProvenanceError,
    ProvenanceRef,
    Version,
)
from evidence import (
    DependenceRelation,
    EvidenceActivity,
    assess_dependence,
    assess_evidence,
)
from novelty import Candidate, NoveltyActivity, assess_novelty
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from validation import (
    AggregationPolicy,
    Outcome,
    ReviewVerdict,
    RevisionRef,
    Submission,
    ValidationAction,
    WorkflowActivity,
    aggregate,
    assign,
    record_review,
    submit,
)

from ceg.errors import ClaimContextMissingError
from ceg.workbench import ResearchClaim

from .packet import normalize, origin

_V1 = Version(1)
_POLICY = AggregationPolicy(method_version=_V1, minimum_reviews=2)
_COORDINATOR = "system:community-panel"


@dataclass(frozen=True)
class Ballot:
    """A submitted review. Confidence is recorded but carries no vote weight."""

    reviewer: str
    verdict: str
    rationale: str
    time: datetime
    confidence: float | None = None

    def __post_init__(self) -> None:
        try:
            verdict = ReviewVerdict(self.verdict)
        except ValueError as exc:
            raise MalformedInputError("Expected supports, rejects or abstain") from exc
        if self.confidence is None:
            if verdict is not ReviewVerdict.ABSTAIN:
                raise MalformedInputError("Non-abstaining reviews require confidence")
        elif (
            isinstance(self.confidence, bool)
            or not isinstance(self.confidence, (int, float))
            or not 0 <= self.confidence <= 1
        ):
            raise MalformedInputError("Review confidence must be between 0 and 1")
        if not isinstance(self.time, datetime) or self.time.utcoffset() != timedelta(0):
            raise MalformedInputError("Review time must be aware UTC")
        if (
            not isinstance(self.rationale, str)
            or not self.rationale.strip()
            or len(self.rationale) > 8192
            or not self.rationale.isprintable()
        ):
            raise MalformedInputError("Provide a printable, nonblank review rationale")


def _key(*parts: object) -> str:
    encoded = json.dumps(parts, separators=(",", ":"), allow_nan=False)
    return "community:" + hashlib.sha256(encoded.encode()).hexdigest()


@dataclass(frozen=True)
class _Permit:
    """Limit each replay step to one actor, action and target."""

    actor: AgentRef
    action: ValidationAction
    subject: Id

    def allows(self, actor: AgentRef, action: ValidationAction, subject: Id) -> bool:
        return (actor, action, subject) == (self.actor, self.action, self.subject)


class _Replay:
    """Reconstruct derived anchors without inventing missing source records."""

    def __init__(
        self, claim: ResearchClaim, lineage: tuple[ProvenanceAnchor, ...], author: str
    ) -> None:
        self.claim = claim
        self.scope = _key(str(claim.ref), claim.timestamp.isoformat(), author)
        self.store = InMemoryLineageStore()
        # Workbench trails contain an activity and a session root, leaf first.
        for anchor in sorted(lineage, key=lambda item: item.parent is not None):
            self.store.append_anchor(anchor)
        if self.store.latest_anchor(claim.provenance.record) is None:
            raise MissingProvenanceError("Missing claim revision provenance")

    def anchor(self, name: str, when: datetime, tag: str = "") -> ProvenanceRef:
        anchor = ProvenanceAnchor(
            id=Id(IdKind.PROVENANCE, _key(self.scope, name, tag)),
            version=_V1,
            label=f"Community panel {name}",
            parent=self.claim.provenance,
            timestamp=when,
        )
        return ProvenanceRef(self.store.append_anchor(anchor).id)

    def agent(self, name: str, when: datetime) -> AgentRef:
        # Record the exact local participation separately from the stable agent.
        tag = _key(name, when.isoformat())
        return self.store.append_agent(
            AgentRef(
                id=Id(IdKind.AGENT, _key(self.scope, "participant", tag)),
                agent=Id(IdKind.AGENT, name),
                label=name,
                version=_V1,
                timestamp=when,
                provenance=self.anchor("participant", when, tag),
            )
        )

    def workflow(
        self, action: ValidationAction, actor: AgentRef, when: datetime, tag: str = ""
    ) -> WorkflowActivity:
        return WorkflowActivity(
            id=Id(IdKind.ACTIVITY, _key(self.scope, action.value, tag)),
            version=_V1,
            provenance=self.anchor(action.value, when, tag),
            timestamp=when,
            method=f"ceg.community.{action.value}-v1",
            action=action,
            actor=actor,
        )

    def evidence_activity(self, method: str) -> EvidenceActivity:
        return EvidenceActivity(
            id=Id(IdKind.ACTIVITY, _key(self.scope, method)),
            version=_V1,
            provenance=self.anchor(method, self.claim.timestamp),
            timestamp=self.claim.timestamp,
            method=method,
        )

    def submission(self, author: AgentRef) -> Submission:
        claim = self.claim
        if claim.context is None:
            raise ClaimContextMissingError(claim.id)
        candidate = Candidate(
            id=claim.id,
            version=_V1,
            claim_version=claim.version,
            proposition=claim.statement,
            context=claim.context,
            provenance=claim.provenance,
            timestamp=claim.timestamp,
        )
        # No prior selection or reasoning was supplied. Preserve both flags.
        novelty = assess_novelty(
            candidate,
            (),
            NoveltyActivity(
                id=Id(IdKind.ACTIVITY, _key(self.scope, "novelty")),
                version=_V1,
                provenance=self.anchor("novelty", claim.timestamp),
                context_provenance=self.anchor("context", claim.timestamp),
                timestamp=claim.timestamp,
                method="ceg.novelty.exact-context-v1",
            ),
        )
        evidence = tuple(item.evidence for item in claim.evidence)
        bearing = self.evidence_activity("declared-bearing-v1")
        dependence = assess_dependence(
            evidence, self.evidence_activity("source-dependence-v1")
        )
        # CEG.add_evidence issues fresh source IDs even for identical labels.
        # Withhold a misleading independence result without changing the links.
        sources = {origin(item.source_label) for item in claim.evidence}
        ambiguous = (
            len(sources) != len(evidence)
            and dependence.relation is DependenceRelation.INDEPENDENT
        )
        return submit(
            candidate,
            novelty,
            evidence,
            tuple(assess_evidence(item, bearing) for item in evidence),
            None if ambiguous else dependence,
            (),
            (author,),
            self.workflow(ValidationAction.SUBMIT, author, claim.timestamp),
            authority=_Permit(author, ValidationAction.SUBMIT, claim.id),
            provenance=self.store,
        )


def evaluate(
    claim: ResearchClaim,
    lineage: tuple[ProvenanceAnchor, ...],
    author: str,
    ballots: tuple[Ballot, ...],
) -> Outcome:
    """Derive an auditable procedural outcome from a complete, screened panel.

    Pass the workbench provenance trails for every revision through the target,
    including any context vocabulary from another session. A replacement panel
    for the same claim preserves the submission and produces a distinct outcome.
    """
    if len(ballots) != _POLICY.minimum_reviews:
        raise MalformedInputError("A complete panel requires exactly two reviews")
    names = (author, _COORDINATOR, *(item.reviewer for item in ballots))
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise MalformedInputError("Panel identities must be nonblank")
    if len(set(map(normalize, names))) != len(names):
        raise MalformedInputError("Author, coordinator and reviewers must be distinct")

    run = _Replay(claim, lineage, author)
    submission = run.submission(run.agent(author, claim.timestamp))
    coordinator = run.agent(_COORDINATOR, claim.timestamp)
    references = tuple(
        RevisionRef(item.id, item.version) for item in submission.evidence
    )
    reviews = []
    for vote in sorted(ballots, key=lambda item: (item.time, item.reviewer)):
        reviewer = run.agent(vote.reviewer, vote.time)
        assignment = assign(
            submission,
            reviewer,
            (),
            True,
            run.workflow(
                ValidationAction.ASSIGN, coordinator, vote.time, reviewer.id.value
            ),
            authority=_Permit(coordinator, ValidationAction.ASSIGN, submission.id),
            provenance=run.store,
        )
        confidence = float(vote.confidence) if vote.confidence is not None else None
        tag = _key(reviewer.id.value, vote.verdict, vote.rationale, confidence)
        reviews.append(
            record_review(
                submission,
                assignment,
                ReviewVerdict(vote.verdict),
                vote.rationale,
                confidence,
                (),
                references,
                (),
                run.workflow(ValidationAction.REVIEW, reviewer, vote.time, tag),
                authority=_Permit(reviewer, ValidationAction.REVIEW, submission.id),
                provenance=run.store,
            )
        )
    return aggregate(
        submission,
        tuple(reviews),
        _POLICY,
        run.workflow(
            ValidationAction.AGGREGATE,
            coordinator,
            reviews[-1].timestamp,
            _key(*(review.id.value for review in reviews)),
        ),
        authority=_Permit(coordinator, ValidationAction.AGGREGATE, submission.id),
        provenance=run.store,
    )
