"""Public-contract fixtures spanning validation, reputation, and provenance."""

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
from novelty import Candidate, NoveltyActivity, NoveltyAssessment, assess_novelty
from ontology import Property, Term
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from reasoning import CompositeAssessment, CompositeStatus
from reputation import (
    ReliabilityEstimate,
    ReputationAction,
    ReputationActivity,
    build_profile,
    estimate_reliability,
)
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

from economics import EconomicsAction, EconomicsActivity

NOW = datetime(2026, 9, 2, tzinfo=timezone.utc)
V1 = Version(1)
DOMAIN = Id(IdKind.ONTOLOGY_TERM, "economics-domain")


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
    def __init__(self, *, allow: bool = True, malformed: bool = False) -> None:
        self.allow = allow
        self.malformed = malformed

    def allows(self, actor: AgentRef, action: object, subject: Id) -> bool:
        del actor, action, subject
        return "yes" if self.malformed else self.allow  # type: ignore[return-value]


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


def economics_activity(
    lineage: Lineage,
    action: EconomicsAction,
    actor: AgentRef,
    value: str,
    *,
    version: Version = V1,
    offset_seconds: int = 0,
) -> EconomicsActivity:
    return EconomicsActivity(
        id=Id(IdKind.ACTIVITY, f"economics:{action.value}:{value}"),
        version=version,
        provenance=lineage.next_ref(f"economics-activity:{action.value}:{value}"),
        timestamp=NOW + timedelta(seconds=offset_seconds),
        action=action,
        method=f"ceg.economics.{action.value}-v{version.major}",
        actor=actor,
    )


def _upstream(
    lineage: Lineage,
) -> tuple[
    Candidate,
    NoveltyAssessment,
    Evidence,
    EvidenceAssessment,
    DependenceAssessment,
    CompositeAssessment,
]:
    context = Context(
        id=Id(IdKind.CONTEXT, "economics-fixture-context"),
        version=V1,
        provenance=lineage.next_ref("context"),
        timestamp=NOW,
        dimensions=(
            Dimension(
                property=Property(
                    id=Id(IdKind.ONTOLOGY_PROPERTY, "economics-domain-property"),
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
                        label="economics domain",
                    ),
                    text="Canonical context for an economics fixture",
                ),
            ),
        ),
    )
    candidate = Candidate(
        id=Id(IdKind.CLAIM, "economics-candidate"),
        version=V1,
        provenance=lineage.next_ref("candidate"),
        timestamp=NOW,
        claim_version=V1,
        proposition="A generic contextual proposition",
        context=context,
    )
    prior = Candidate(
        id=Id(IdKind.CLAIM, "economics-prior"),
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
            id=Id(IdKind.ACTIVITY, "economics-novelty"),
            version=V1,
            provenance=lineage.next_ref("novelty"),
            context_provenance=lineage.next_ref("novelty-context"),
            timestamp=NOW,
            method="ceg.novelty.exact-context-v1",
        ),
    )
    evidence = Evidence(
        id=Id(IdKind.EVIDENCE, "economics-evidence"),
        version=V1,
        provenance=lineage.next_ref("evidence"),
        timestamp=NOW,
        observation=Id(IdKind.OBSERVATION, "economics-observation"),
        observation_version=V1,
        claim=candidate.id,
        link=SourceLink(
            item=Id(IdKind.EVIDENCE, "economics-evidence"),
            source=Id(IdKind.SOURCE, "economics-source"),
        ),
        direction=EvidenceDirection.SUPPORT,
        label="Generic source-linked evidence",
    )
    assessment = EvidenceAssessment(
        id=Id(IdKind.RESULT, "economics-evidence-assessment"),
        version=V1,
        provenance=lineage.next_ref("evidence-assessment"),
        timestamp=NOW,
        evidence=evidence.id,
        evidence_version=V1,
        claim=candidate.id,
        bearing=EvidenceBearing.SUPPORT,
        activity=Id(IdKind.ACTIVITY, "economics-evidence-activity"),
        method="declared-bearing-v1",
    )
    dependence = DependenceAssessment(
        id=Id(IdKind.RESULT, "economics-dependence"),
        version=V1,
        provenance=lineage.next_ref("dependence"),
        timestamp=NOW,
        items=(evidence.id,),
        item_versions=(V1,),
        relation=DependenceRelation.INDEPENDENT,
        activity=Id(IdKind.ACTIVITY, "economics-dependence-activity"),
        method="source-dependence-v1",
    )
    reasoning = CompositeAssessment(
        id=Id(IdKind.RESULT, "economics-reasoning"),
        version=V1,
        provenance=lineage.next_ref("reasoning"),
        timestamp=NOW,
        request=Id(IdKind.QUERY, "economics-query"),
        request_version=V1,
        target=candidate.id,
        target_version=V1,
        context=context,
        results=(),
        status=CompositeStatus.COMPLETE,
        missing=(),
        activity=Id(IdKind.ACTIVITY, "economics-reasoning-activity"),
        method="lossless-compose-v1",
    )
    return candidate, novelty, evidence, assessment, dependence, reasoning


def outcome_with_reviews(
    lineage: Lineage,
    verdicts: tuple[ReviewVerdict, ...],
    *,
    confidences: tuple[float | None, ...] | None = None,
    suffix: str = "base",
) -> tuple[Outcome, tuple[Review, ...], AgentRef]:
    author = agent(lineage, f"author-{suffix}")
    candidate, novelty, evidence, assessment, dependence, reasoning = _upstream(lineage)
    submission = submit(
        candidate,
        novelty,
        (evidence,),
        (assessment,),
        dependence,
        (reasoning,),
        (author,),
        validation_activity(
            lineage, ValidationAction.SUBMIT, author, f"submit-{suffix}"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    supplied_confidences = confidences or tuple(
        None if verdict is ReviewVerdict.ABSTAIN else 0.8 for verdict in verdicts
    )
    reviews: list[Review] = []
    for index, (verdict, confidence) in enumerate(
        zip(verdicts, supplied_confidences, strict=True)
    ):
        reviewer = agent(lineage, f"reviewer-{suffix}-{index}")
        assignment = assign(
            submission,
            reviewer,
            (),
            True,
            validation_activity(
                lineage, ValidationAction.ASSIGN, author, f"assign-{suffix}-{index}"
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
                    lineage,
                    ValidationAction.REVIEW,
                    reviewer,
                    f"review-{suffix}-{index}",
                ),
                authority=Authority(),
                provenance=lineage.store,
            )
        )
    outcome = aggregate(
        submission,
        tuple(reviews),
        AggregationPolicy(method_version=V1, minimum_reviews=2),
        validation_activity(
            lineage, ValidationAction.AGGREGATE, author, f"aggregate-{suffix}"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    return outcome, tuple(reviews), author


def abstaining_reliability(lineage: Lineage, subject: AgentRef) -> ReliabilityEstimate:
    coordinator = agent(lineage, "reputation-coordinator")
    profile_activity = ReputationActivity(
        id=Id(IdKind.ACTIVITY, f"reputation:profile:{subject.id.value}"),
        version=V1,
        provenance=lineage.next_ref("reputation-profile-activity"),
        timestamp=NOW,
        action=ReputationAction.BUILD_PROFILE,
        method="ceg.reputation.build-profile-v1",
        actor=coordinator,
    )
    profile = build_profile(
        subject,
        DOMAIN,
        V1,
        (),
        profile_activity,
        authority=Authority(),
        provenance=lineage.store,
    )
    estimate_activity = ReputationActivity(
        id=Id(IdKind.ACTIVITY, f"reputation:estimate:{subject.id.value}"),
        version=V1,
        provenance=lineage.next_ref("reputation-estimate-activity"),
        timestamp=NOW,
        action=ReputationAction.ESTIMATE,
        method="ceg.reputation.estimate-v1",
        actor=coordinator,
    )
    return estimate_reliability(
        profile,
        estimate_activity,
        authority=Authority(),
        provenance=lineage.store,
    )
