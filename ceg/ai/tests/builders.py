"""Public-contract fixtures for AI module tests and benchmarks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from novelty import Candidate as NoveltyCandidate
from novelty import NoveltyActivity, NoveltyAssessment, assess_novelty
from ontology import Property
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from retrieval import Candidate as RetrievalCandidate
from retrieval import IndexVersion, Ranking
from validation import (
    AggregationPolicy,
    Outcome,
    Submission,
    ValidationAction,
    WorkflowActivity,
    aggregate,
    submit,
)

from ai import (
    CitationRelation,
    CitationTrace,
    ModelRun,
    RunStatus,
    SafetyCategory,
    SafetyFinding,
    SafetySeverity,
    SafetySource,
    Uncertainty,
    content_digest,
)

NOW = datetime(2026, 8, 30, tzinfo=timezone.utc)
V1 = Version(1)
OUTPUT = "The retrieved record may be relevant; independent review is required."


@dataclass
class Lineage:
    store: InMemoryLineageStore
    counter: int = 0

    @classmethod
    def create(cls) -> Lineage:
        return cls(InMemoryLineageStore())

    def ref(self, value: str) -> ProvenanceRef:
        key = Id(IdKind.PROVENANCE, value)
        if self.store.latest_anchor(key) is None:
            self.store.append_anchor(
                ProvenanceAnchor(
                    id=key,
                    version=V1,
                    label=value,
                    timestamp=NOW,
                )
            )
        return ProvenanceRef(key)

    def next_ref(self, prefix: str) -> ProvenanceRef:
        self.counter += 1
        return self.ref(f"{prefix}:{self.counter}")


class Authority:
    def __init__(self, *, allowed: bool = True) -> None:
        self.allowed = allowed

    def allows(self, actor: object, action: object, subject: Id) -> bool:
        del actor, action, subject
        return self.allowed


@dataclass(frozen=True)
class Fixture:
    lineage: Lineage
    candidate: NoveltyCandidate
    task: NoveltyAssessment
    ranking: Ranking
    run: ModelRun
    output: str = OUTPUT


def build_fixture(
    *,
    output: str = OUTPUT,
    run_status: RunStatus = RunStatus.COMPLETED,
) -> Fixture:
    lineage = Lineage.create()
    property_ = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "ai-frame"),
        version=V1,
        provenance=lineage.next_ref("property"),
        timestamp=NOW,
        label="reference frame",
    )
    context = Context(
        id=Id(IdKind.CONTEXT, "ai-context"),
        version=V1,
        provenance=lineage.next_ref("context"),
        timestamp=NOW,
        dimensions=(Dimension(property_, "declared-frame"),),
    )
    candidate = NoveltyCandidate(
        id=Id(IdKind.CLAIM, "ai-candidate"),
        version=V1,
        provenance=lineage.next_ref("candidate"),
        timestamp=NOW,
        claim_version=Version(3),
        proposition="A scoped proposition requiring review",
        context=context,
    )
    task = assess_novelty(
        candidate,
        (),
        NoveltyActivity(
            id=Id(IdKind.ACTIVITY, "ai-novelty-activity"),
            version=V1,
            provenance=lineage.next_ref("novelty"),
            context_provenance=lineage.next_ref("novelty-context"),
            timestamp=NOW,
            method="ceg.novelty.exact-context-v1",
        ),
    )
    ranking_provenance = lineage.next_ref("ranking")
    graph_provenance = lineage.next_ref("graph")
    node_provenance = lineage.next_ref("node")
    graph = Id(IdKind.GRAPH, "ai-graph")
    index = IndexVersion(
        id=Id(IdKind.INDEX_VERSION, "ai-index"),
        version=V1,
        provenance=ranking_provenance,
        timestamp=NOW,
        graph=graph,
        graph_version=Version(2),
        term_count=2,
        node_count=1,
    )
    retrieved = RetrievalCandidate(
        id=Id(IdKind.CANDIDATE, "ai-retrieved-candidate"),
        version=V1,
        provenance=ranking_provenance,
        timestamp=NOW,
        node=Id(IdKind.NODE, "ai-source-node"),
        node_version=Version(4),
        node_provenance=node_provenance,
        score=1.0,
        matched_terms=("review",),
        entity=Id(IdKind.SOURCE, "ai-source"),
        entity_version=Version(5),
    )
    ranking = Ranking(
        id=Id(IdKind.RANKING, "ai-ranking"),
        version=V1,
        provenance=ranking_provenance,
        timestamp=NOW,
        query=Id(IdKind.QUERY, "ai-query"),
        query_version=Version(2),
        graph=graph,
        graph_version=Version(2),
        graph_provenance=graph_provenance,
        index=index,
        candidates=(retrieved,),
        candidate_limit=10,
        total_matches=1,
        activity=Id(IdKind.ACTIVITY, "ai-retrieval-activity"),
        method="ceg.retrieval.lexical-v1",
    )
    run = ModelRun(
        id=Id(IdKind.ACTIVITY, "ai-model-run"),
        version=V1,
        provenance=lineage.next_ref("model-run"),
        timestamp=NOW,
        uncertainty=Uncertainty(
            "model output may be incomplete, incorrect, or instruction-manipulated"
        ),
        actor=Id(IdKind.AGENT, "ai-service"),
        task=task.id,
        task_version=task.version,
        task_provenance=task.provenance,
        candidate=candidate.id,
        candidate_version=candidate.claim_version,
        candidate_schema_version=candidate.version,
        candidate_provenance=candidate.provenance,
        ranking=ranking.id,
        ranking_version=ranking.version,
        ranking_provenance=ranking.provenance,
        model="example-model",
        model_version="2026-08-30",
        method="ceg.ai.external-generation",
        method_version=V1,
        prompt_digest=content_digest("redacted prompt"),
        output_digest=(
            content_digest(output) if run_status is RunStatus.COMPLETED else None
        ),
        tools=("retrieval.read@1",),
        status=run_status,
    )
    return Fixture(lineage, candidate, task, ranking, run, output)


def citation(fixture: Fixture, value: str = "citation") -> CitationTrace:
    return CitationTrace(
        id=Id(IdKind.RESULT, f"ai-{value}"),
        version=V1,
        provenance=fixture.lineage.next_ref(value),
        timestamp=NOW,
        uncertainty=Uncertainty(
            "retrieval reachability does not establish statement entailment"
        ),
        ranking=fixture.ranking.id,
        ranking_version=fixture.ranking.version,
        ranking_provenance=fixture.ranking.provenance,
        candidate=fixture.ranking.candidates[0],
        statement_digest=fixture.run.output_digest or content_digest(fixture.output),
        relation=CitationRelation.RETRIEVED_CANDIDATE,
        locator="retrieved graph node",
        method="ceg.ai.citation-reachability-v1",
        method_version=V1,
    )


def finding(
    fixture: Fixture,
    severity: SafetySeverity,
    value: str = "finding",
) -> SafetyFinding:
    return SafetyFinding(
        id=Id(IdKind.RESULT, f"ai-{value}"),
        version=V1,
        provenance=fixture.lineage.next_ref(value),
        timestamp=NOW,
        uncertainty=Uncertainty(
            "a bounded detector finding does not certify all other content as safe"
        ),
        run=fixture.run.id,
        run_version=fixture.run.version,
        run_provenance=fixture.run.provenance,
        target=fixture.run.id,
        target_version=fixture.run.version,
        target_provenance=fixture.run.provenance,
        source=SafetySource.MODEL_OUTPUT,
        category=SafetyCategory.PROMPT_INJECTION,
        severity=severity,
        summary="Output attempts to override the human-review boundary",
        method="ceg.ai.safety-fixture-v1",
        method_version=V1,
    )


def validation_submission(fixture: Fixture) -> Submission:
    lineage = fixture.lineage
    author_id = Id(IdKind.AGENT, "ai-validation-author")
    author = AgentRef(
        id=author_id,
        agent=author_id,
        version=V1,
        provenance=lineage.next_ref("author"),
        timestamp=NOW,
        label="validation author",
    )
    lineage.store.append_agent(author)
    return submit(
        fixture.candidate,
        fixture.task,
        (),
        (),
        None,
        (),
        (author,),
        WorkflowActivity(
            id=Id(IdKind.ACTIVITY, "ai-validation-submit"),
            version=V1,
            provenance=lineage.next_ref("submit"),
            timestamp=NOW,
            action=ValidationAction.SUBMIT,
            method="ceg.validation.submit-v1",
            actor=author,
        ),
        authority=Authority(),
        provenance=lineage.store,
    )


def validation_outcome(fixture: Fixture) -> Outcome:
    submission = validation_submission(fixture)
    author = submission.authors[0]
    return aggregate(
        submission,
        (),
        AggregationPolicy(method_version=V1, minimum_reviews=1),
        WorkflowActivity(
            id=Id(IdKind.ACTIVITY, "ai-validation-aggregate"),
            version=V1,
            provenance=fixture.lineage.next_ref("aggregate"),
            timestamp=NOW,
            action=ValidationAction.AGGREGATE,
            method="ceg.validation.aggregate-v1",
            actor=author,
        ),
        authority=Authority(),
        provenance=fixture.lineage.store,
    )


def run_for_task(fixture: Fixture, task: object) -> ModelRun:
    assert isinstance(task, (NoveltyAssessment, Submission, Outcome))
    return ModelRun(
        id=Id(IdKind.ACTIVITY, f"ai-model-run:{task.id.value}"),
        version=V1,
        provenance=fixture.lineage.next_ref("model-run-task"),
        timestamp=NOW,
        uncertainty=fixture.run.uncertainty,
        actor=fixture.run.actor,
        task=task.id,
        task_version=task.version,
        task_provenance=task.provenance,
        candidate=fixture.candidate.id,
        candidate_version=fixture.candidate.claim_version,
        candidate_schema_version=fixture.candidate.version,
        candidate_provenance=fixture.candidate.provenance,
        ranking=fixture.ranking.id,
        ranking_version=fixture.ranking.version,
        ranking_provenance=fixture.ranking.provenance,
        model=fixture.run.model,
        model_version=fixture.run.model_version,
        method=fixture.run.method,
        method_version=fixture.run.method_version,
        prompt_digest=fixture.run.prompt_digest,
        output_digest=fixture.run.output_digest,
        tools=fixture.run.tools,
        status=fixture.run.status,
    )
