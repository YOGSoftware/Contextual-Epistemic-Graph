"""Canonical upstream and workflow builders for validation tests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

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
    Assignment,
    ConflictKind,
    Review,
    ReviewVerdict,
    RevisionRef,
    Submission,
    ValidationAction,
    WorkflowActivity,
    assign,
    record_review,
    submit,
)

NOW = datetime(2026, 8, 21, tzinfo=timezone.utc)
V1 = Version(1)


@dataclass
class LineageFixture:
    store: InMemoryLineageStore
    _counter: int = 0

    @classmethod
    def create(cls) -> LineageFixture:
        return cls(InMemoryLineageStore())

    def ref(self, label: str) -> ProvenanceRef:
        key = Id(IdKind.PROVENANCE, label)
        if self.store.latest_anchor(key) is None:
            self.store.append_anchor(
                ProvenanceAnchor(id=key, version=V1, label=label, timestamp=NOW)
            )
        return ProvenanceRef(key)

    def next_ref(self, label: str) -> ProvenanceRef:
        self._counter += 1
        return self.ref(f"{label}:{self._counter}")


class Authority:
    def __init__(self, denied: tuple[ValidationAction, ...] = ()) -> None:
        self.denied = denied

    def allows(self, actor: AgentRef, action: ValidationAction, subject: Id) -> bool:
        del actor, subject
        return action not in self.denied


def agent(lineage: LineageFixture, value: str) -> AgentRef:
    identifier = Id(IdKind.AGENT, value)
    existing = lineage.store.agent(identifier, V1)
    if existing is not None:
        return existing
    record = AgentRef(
        id=identifier,
        agent=identifier,
        version=V1,
        provenance=lineage.next_ref(f"agent:{value}"),
        timestamp=NOW,
        label=value,
    )
    lineage.store.append_agent(record)
    return record


def workflow_activity(
    lineage: LineageFixture,
    action: ValidationAction,
    actor: AgentRef,
    value: str,
    *,
    version: Version = V1,
) -> WorkflowActivity:
    return WorkflowActivity(
        id=Id(IdKind.ACTIVITY, f"{action.value}:{value}"),
        version=version,
        provenance=lineage.next_ref(f"activity:{action.value}:{value}"),
        timestamp=NOW,
        action=action,
        method=f"ceg.validation.{action.value}-v{version.major}",
        actor=actor,
    )


def upstream_inputs(lineage: LineageFixture):
    dimension = Dimension(
        property=Property(
            id=Id(IdKind.ONTOLOGY_PROPERTY, "validation-domain"),
            version=V1,
            provenance=lineage.next_ref("context-property"),
            label="validation domain",
        ),
        value="bounded-domain",
        definition=Definition(
            term=Term(
                id=Id(IdKind.ONTOLOGY_TERM, "bounded-domain"),
                version=V1,
                provenance=lineage.next_ref("context-term"),
                label="bounded domain",
            ),
            text="A bounded domain used by the review fixture",
        ),
    )
    scope = Context(
        id=Id(IdKind.CONTEXT, "validation-scope"),
        version=V1,
        provenance=lineage.next_ref("context"),
        timestamp=NOW,
        dimensions=(dimension,),
    )
    candidate = Candidate(
        id=Id(IdKind.CLAIM, "candidate-claim"),
        version=V1,
        provenance=lineage.next_ref("candidate"),
        timestamp=NOW,
        claim_version=V1,
        proposition="A bounded, reviewable proposition",
        context=scope,
    )
    prior = Candidate(
        id=Id(IdKind.CLAIM, "prior-claim"),
        version=V1,
        provenance=lineage.next_ref("prior"),
        timestamp=NOW,
        claim_version=V1,
        proposition=candidate.proposition,
        context=scope,
    )
    novelty = assess_novelty(
        candidate,
        (prior,),
        NoveltyActivity(
            id=Id(IdKind.ACTIVITY, "novelty-run"),
            version=V1,
            provenance=lineage.next_ref("novelty-run"),
            context_provenance=lineage.next_ref("novelty-context-run"),
            timestamp=NOW,
            method="ceg.novelty.exact-context-v1",
        ),
    )
    evidence = Evidence(
        id=Id(IdKind.EVIDENCE, "evidence-1"),
        version=V1,
        provenance=lineage.next_ref("evidence-artifact"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, "observation-1"),
        observation_version=V1,
        claim=candidate.id,
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "evidence-1"),
            source=Id(IdKind.SOURCE, "source-1"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="A source-linked evidential artifact",
    )
    evidence_assessment = EvidenceAssessment(
        id=Id(IdKind.RESULT, "evidence-assessment"),
        version=V1,
        provenance=lineage.next_ref("evidence-assessment"),
        timestamp=NOW,
        evidence=evidence.id,
        evidence_version=evidence.version,
        claim=candidate.id,
        bearing=EvidenceBearing.SUPPORT,
        activity=Id(IdKind.ACTIVITY, "evidence-run"),
        method="declared-bearing-v1",
    )
    dependence = DependenceAssessment(
        id=Id(IdKind.RESULT, "dependence-assessment"),
        version=V1,
        provenance=lineage.next_ref("dependence-assessment"),
        timestamp=NOW,
        items=(evidence.id,),
        item_versions=(evidence.version,),
        relation=DependenceRelation.INDEPENDENT,
        activity=Id(IdKind.ACTIVITY, "dependence-run"),
        method="source-dependence-v1",
    )
    reasoning = CompositeAssessment(
        id=Id(IdKind.RESULT, "reasoning-assessment"),
        version=V1,
        provenance=lineage.next_ref("reasoning-assessment"),
        timestamp=NOW,
        request=Id(IdKind.QUERY, "reasoning-request"),
        request_version=V1,
        target=candidate.id,
        target_version=candidate.claim_version,
        context=scope,
        results=(),
        status=CompositeStatus.COMPLETE,
        missing=(),
        activity=Id(IdKind.ACTIVITY, "reasoning-compose"),
        method="lossless-compose-v1",
    )
    return (
        candidate,
        novelty,
        (evidence,),
        (evidence_assessment,),
        dependence,
        (reasoning,),
    )


def submission_record(
    lineage: LineageFixture,
    *,
    author: AgentRef | None = None,
) -> Submission:
    submitter = author or agent(lineage, "author")
    (
        candidate,
        novelty,
        evidence,
        evidence_assessments,
        dependence,
        reasoning,
    ) = upstream_inputs(lineage)
    return submit(
        candidate,
        novelty,
        evidence,
        evidence_assessments,
        dependence,
        reasoning,
        (submitter,),
        workflow_activity(lineage, ValidationAction.SUBMIT, submitter, "submission"),
        authority=Authority(),
        provenance=lineage.store,
    )


def assignment_record(
    lineage: LineageFixture,
    submission: Submission,
    reviewer: AgentRef,
    *,
    value: str,
    conflicts: tuple[ConflictKind, ...] = (),
    independent: bool = True,
) -> Assignment:
    coordinator = agent(lineage, f"coordinator-{value}")
    return assign(
        submission,
        reviewer,
        conflicts,
        independent,
        workflow_activity(lineage, ValidationAction.ASSIGN, coordinator, value),
        authority=Authority(),
        provenance=lineage.store,
    )


def review_record(
    lineage: LineageFixture,
    submission: Submission,
    reviewer: AgentRef,
    verdict: ReviewVerdict,
    *,
    value: str,
    confidence: float | None = 0.8,
) -> Review:
    assignment = assignment_record(
        lineage, submission, reviewer, value=f"assignment-{value}"
    )
    return record_review(
        submission,
        assignment,
        verdict,
        f"Auditable rationale from {reviewer.label}",
        confidence,
        (Id(IdKind.ONTOLOGY_TERM, "review-domain"),),
        tuple(RevisionRef(item.id, item.version) for item in submission.evidence),
        tuple(RevisionRef(item.id, item.version) for item in submission.reasoning),
        workflow_activity(lineage, ValidationAction.REVIEW, reviewer, value),
        authority=Authority(),
        provenance=lineage.store,
    )


def policy(version: Version = V1, quorum: int = 2) -> AggregationPolicy:
    return AggregationPolicy(method_version=version, minimum_reviews=quorum)
