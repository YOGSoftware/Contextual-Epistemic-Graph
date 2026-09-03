"""Small public-contract builders for reputation dependency tests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from context import Context, Definition, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from evidence import (
    DependenceAssessment,
    DependenceRelation,
    Evidence,
    EvidenceAssessment,
    EvidenceBearing,
    EvidenceDirection,
    SourceLink,
)
from novelty import Candidate, NoveltyActivity, assess_novelty
from ontology import Property, Term
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from reasoning import CompositeAssessment, CompositeStatus
from validation import (
    AggregationPolicy,
    Outcome,
    Review,
    ReviewVerdict,
    RevisionRef,
    ValidationAction,
    WorkflowActivity,
    aggregate,
    assign,
    record_review,
    submit,
)

from reputation import ReputationAction, ReputationActivity

NOW = datetime(2026, 8, 28, tzinfo=timezone.utc)
V1 = Version(1)
DOMAIN = Id(IdKind.ONTOLOGY_TERM, "review-domain")


@dataclass
class Lineage:
    store: InMemoryLineageStore
    counter: int = 0

    @classmethod
    def create(cls) -> Lineage:
        return cls(InMemoryLineageStore())

    def ref(self, label: str) -> ProvenanceRef:
        key = Id(IdKind.PROVENANCE, label)
        if self.store.latest_anchor(key) is None:
            self.store.append_anchor(
                ProvenanceAnchor(id=key, version=V1, label=label, timestamp=NOW)
            )
        return ProvenanceRef(key)

    def next_ref(self, label: str) -> ProvenanceRef:
        self.counter += 1
        return self.ref(f"{label}:{self.counter}")


class Authority:
    def __init__(self, *, allow: bool = True) -> None:
        self.allow = allow

    def allows(self, actor: AgentRef, action: object, subject: Id) -> bool:
        del actor, action, subject
        return self.allow


def agent(lineage: Lineage, value: str, *, version: Version = V1) -> AgentRef:
    key = Id(IdKind.AGENT, value)
    existing = lineage.store.agent(key, version)
    if existing is not None:
        return existing
    record = AgentRef(
        id=key,
        agent=key,
        version=version,
        provenance=lineage.next_ref(f"agent:{value}:{version}"),
        timestamp=NOW,
        label=value,
    )
    lineage.store.append_agent(record)
    return record


def validation_activity(
    lineage: Lineage,
    action: ValidationAction,
    actor: AgentRef,
    value: str,
) -> WorkflowActivity:
    return WorkflowActivity(
        id=Id(IdKind.ACTIVITY, f"validation:{action.value}:{value}"),
        version=V1,
        provenance=lineage.next_ref(f"validation-activity:{action.value}:{value}"),
        timestamp=NOW,
        action=action,
        method=f"ceg.validation.{action.value}-v1",
        actor=actor,
    )


def reputation_activity(
    lineage: Lineage,
    action: ReputationAction,
    actor: AgentRef,
    value: str,
    *,
    offset_seconds: int = 0,
    version: Version = V1,
) -> ReputationActivity:
    return ReputationActivity(
        id=Id(IdKind.ACTIVITY, f"reputation:{action.value}:{value}"),
        version=version,
        provenance=lineage.next_ref(f"reputation-activity:{action.value}:{value}"),
        timestamp=NOW + timedelta(seconds=offset_seconds),
        action=action,
        method=f"ceg.reputation.{action.value}-v{version.major}",
        actor=actor,
    )


def _upstream(lineage: Lineage):
    context = Context(
        id=Id(IdKind.CONTEXT, "reputation-fixture-context"),
        version=V1,
        provenance=lineage.next_ref("context"),
        timestamp=NOW,
        dimensions=(
            Dimension(
                property=Property(
                    id=Id(IdKind.ONTOLOGY_PROPERTY, "review-domain-property"),
                    version=V1,
                    provenance=lineage.next_ref("context-property"),
                    label="review domain",
                ),
                value=DOMAIN.value,
                definition=Definition(
                    term=Term(
                        id=DOMAIN,
                        version=V1,
                        provenance=lineage.next_ref("context-term"),
                        label="review domain",
                    ),
                    text="Canonical domain for a reputation fixture",
                ),
            ),
        ),
    )
    candidate = Candidate(
        id=Id(IdKind.CLAIM, "reputation-candidate"),
        version=V1,
        provenance=lineage.next_ref("candidate"),
        timestamp=NOW,
        claim_version=V1,
        proposition="A generic proposition under review",
        context=context,
    )
    prior = Candidate(
        id=Id(IdKind.CLAIM, "reputation-prior"),
        version=V1,
        provenance=lineage.next_ref("prior"),
        timestamp=NOW,
        claim_version=V1,
        proposition=candidate.proposition,
        context=context,
    )
    novelty = assess_novelty(
        candidate,
        (prior,),
        NoveltyActivity(
            id=Id(IdKind.ACTIVITY, "reputation-novelty"),
            version=V1,
            provenance=lineage.next_ref("novelty"),
            context_provenance=lineage.next_ref("novelty-context"),
            timestamp=NOW,
            method="ceg.novelty.exact-context-v1",
        ),
    )
    evidence = Evidence(
        id=Id(IdKind.EVIDENCE, "reputation-evidence"),
        version=V1,
        provenance=lineage.next_ref("evidence"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, "reputation-observation"),
        observation_version=V1,
        claim=candidate.id,
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "reputation-evidence"),
            source=Id(IdKind.SOURCE, "reputation-source"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="Generic source-linked evidence",
    )
    assessment = EvidenceAssessment(
        id=Id(IdKind.RESULT, "reputation-evidence-assessment"),
        version=V1,
        provenance=lineage.next_ref("evidence-assessment"),
        timestamp=NOW,
        evidence=evidence.id,
        evidence_version=V1,
        claim=candidate.id,
        bearing=EvidenceBearing.SUPPORT,
        activity=Id(IdKind.ACTIVITY, "reputation-evidence-activity"),
        method="declared-bearing-v1",
    )
    dependence = DependenceAssessment(
        id=Id(IdKind.RESULT, "reputation-dependence"),
        version=V1,
        provenance=lineage.next_ref("dependence"),
        timestamp=NOW,
        items=(evidence.id,),
        item_versions=(V1,),
        relation=DependenceRelation.INDEPENDENT,
        activity=Id(IdKind.ACTIVITY, "reputation-dependence-activity"),
        method="source-dependence-v1",
    )
    reasoning = CompositeAssessment(
        id=Id(IdKind.RESULT, "reputation-reasoning"),
        version=V1,
        provenance=lineage.next_ref("reasoning"),
        timestamp=NOW,
        request=Id(IdKind.QUERY, "reputation-query"),
        request_version=V1,
        target=candidate.id,
        target_version=V1,
        context=context,
        results=(),
        status=CompositeStatus.COMPLETE,
        missing=(),
        activity=Id(IdKind.ACTIVITY, "reputation-reasoning-activity"),
        method="lossless-compose-v1",
    )
    return candidate, novelty, evidence, assessment, dependence, reasoning


def outcome_with_reviews(
    lineage: Lineage,
    verdicts: tuple[ReviewVerdict, ...],
    *,
    confidences: tuple[float | None, ...] | None = None,
) -> tuple[Outcome, tuple[Review, ...]]:
    author = agent(lineage, "author")
    candidate, novelty, evidence, assessment, dependence, reasoning = _upstream(lineage)
    submission = submit(
        candidate,
        novelty,
        (evidence,),
        (assessment,),
        dependence,
        (reasoning,),
        (author,),
        validation_activity(lineage, ValidationAction.SUBMIT, author, "submit"),
        authority=Authority(),
        provenance=lineage.store,
    )
    supplied_confidences = confidences or tuple(
        None if verdict is ReviewVerdict.ABSTAIN else 0.8 for verdict in verdicts
    )
    reviews: list[Review] = []
    for index, (verdict, confidence) in enumerate(zip(verdicts, supplied_confidences)):
        reviewer = agent(lineage, f"reviewer-{index}")
        assignment = assign(
            submission,
            reviewer,
            (),
            True,
            validation_activity(
                lineage, ValidationAction.ASSIGN, author, f"assign-{index}"
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        reviews.append(
            record_review(
                submission,
                assignment,
                verdict,
                f"Rationale for review {index}",
                confidence,
                (DOMAIN,),
                (RevisionRef(evidence.id, evidence.version),),
                (RevisionRef(reasoning.id, reasoning.version),),
                validation_activity(
                    lineage, ValidationAction.REVIEW, reviewer, f"review-{index}"
                ),
                authority=Authority(),
                provenance=lineage.store,
            )
        )
    outcome = aggregate(
        submission,
        tuple(reviews),
        AggregationPolicy(method_version=V1, minimum_reviews=2),
        validation_activity(lineage, ValidationAction.AGGREGATE, author, "aggregate"),
        authority=Authority(),
        provenance=lineage.store,
    )
    return outcome, tuple(reviews)
