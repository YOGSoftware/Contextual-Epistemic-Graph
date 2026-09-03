"""Retrieval, novelty, AI, provenance, and storage boundary regression."""

from datetime import datetime, timezone

from ai import (
    CitationRelation,
    CitationTrace,
    ModelRun,
    ProposalStatus,
    RunStatus,
    Uncertainty,
    build_proposal,
    content_digest,
)
from api import (
    EpistemicDTO,
    Field,
    JSONObject,
    ResourceLink,
    ResourceRevision,
    project_resource,
)
from context import Context, Dimension
from core import Id, IdKind, ProvenanceRef, Version
from novelty import Candidate as NoveltyCandidate
from novelty import NoveltyActivity, assess_novelty
from ontology import Property
from provenance import InMemoryLineageStore, ProvenanceAnchor
from retrieval import Candidate as RetrievalCandidate
from retrieval import IndexVersion, Ranking
from storage import InMemoryRepositoryAdapter, Record

NOW = datetime(2026, 8, 30, tzinfo=timezone.utc)
V1 = Version(1)


class AllowAI:
    def allows(self, actor: Id, action: object, subject: Id) -> bool:
        del actor, action, subject
        return True


def test_retrieval_novelty_ai_provenance_and_storage_preserve_exact_boundary():
    lineage = InMemoryLineageStore()

    def provenance(value: str) -> ProvenanceRef:
        key = Id(IdKind.PROVENANCE, value)
        lineage.append_anchor(
            ProvenanceAnchor(
                id=key,
                version=V1,
                label=value,
                timestamp=NOW,
            )
        )
        return ProvenanceRef(key)

    context = Context(
        id=Id(IdKind.CONTEXT, "ai-integration-context"),
        version=Version(2),
        provenance=provenance("ai-integration-context"),
        timestamp=NOW,
        dimensions=(
            Dimension(
                Property(
                    id=Id(IdKind.ONTOLOGY_PROPERTY, "ai-integration-frame"),
                    version=Version(3),
                    provenance=provenance("ai-integration-property"),
                    timestamp=NOW,
                    label="reference frame",
                ),
                "declared-frame",
            ),
        ),
    )
    candidate = NoveltyCandidate(
        id=Id(IdKind.CLAIM, "ai-integration-claim"),
        version=V1,
        provenance=provenance("ai-integration-candidate"),
        timestamp=NOW,
        claim_version=Version(4),
        proposition="A scoped claim proposed for machine-assisted review",
        context=context,
    )
    novelty = assess_novelty(
        candidate,
        (),
        NoveltyActivity(
            id=Id(IdKind.ACTIVITY, "ai-integration-novelty"),
            version=V1,
            provenance=provenance("ai-integration-novelty"),
            context_provenance=provenance("ai-integration-comparison"),
            timestamp=NOW,
            method="ceg.novelty.exact-context-v1",
        ),
    )
    ranking_provenance = provenance("ai-integration-ranking")
    graph = Id(IdKind.GRAPH, "ai-integration-graph")
    retrieved = RetrievalCandidate(
        id=Id(IdKind.CANDIDATE, "ai-integration-retrieved"),
        version=V1,
        provenance=ranking_provenance,
        timestamp=NOW,
        node=Id(IdKind.NODE, "ai-integration-node"),
        node_version=Version(5),
        node_provenance=provenance("ai-integration-node"),
        score=1.0,
        matched_terms=("review",),
        entity=Id(IdKind.SOURCE, "ai-integration-source"),
        entity_version=Version(6),
    )
    ranking = Ranking(
        id=Id(IdKind.RANKING, "ai-integration-ranking"),
        version=V1,
        provenance=ranking_provenance,
        timestamp=NOW,
        query=Id(IdKind.QUERY, "ai-integration-query"),
        query_version=Version(7),
        graph=graph,
        graph_version=Version(8),
        graph_provenance=provenance("ai-integration-graph"),
        index=IndexVersion(
            id=Id(IdKind.INDEX_VERSION, "ai-integration-index"),
            version=V1,
            provenance=ranking_provenance,
            timestamp=NOW,
            graph=graph,
            graph_version=Version(8),
            term_count=1,
            node_count=1,
        ),
        candidates=(retrieved,),
        candidate_limit=10,
        total_matches=1,
        activity=Id(IdKind.ACTIVITY, "ai-integration-retrieval"),
        method="ceg.retrieval.lexical-v1",
    )
    output = "The retrieved source may be relevant; human review is required."
    run = ModelRun(
        id=Id(IdKind.ACTIVITY, "ai-integration-model-run"),
        version=V1,
        provenance=provenance("ai-integration-model-run"),
        timestamp=NOW,
        uncertainty=Uncertainty("machine output can be incomplete or incorrect"),
        actor=Id(IdKind.AGENT, "ai-integration-service"),
        task=novelty.id,
        task_version=novelty.version,
        task_provenance=novelty.provenance,
        candidate=candidate.id,
        candidate_version=candidate.claim_version,
        candidate_schema_version=candidate.version,
        candidate_provenance=candidate.provenance,
        ranking=ranking.id,
        ranking_version=ranking.version,
        ranking_provenance=ranking.provenance,
        model="integration-model",
        model_version="fixture-v1",
        method="ceg.ai.external-generation",
        method_version=V1,
        prompt_digest=content_digest("redacted integration prompt"),
        output_digest=content_digest(output),
        tools=("retrieval.read@1",),
        status=RunStatus.COMPLETED,
    )
    citation = CitationTrace(
        id=Id(IdKind.RESULT, "ai-integration-citation"),
        version=V1,
        provenance=provenance("ai-integration-citation"),
        timestamp=NOW,
        uncertainty=Uncertainty("retrieval reachability does not establish entailment"),
        ranking=ranking.id,
        ranking_version=ranking.version,
        ranking_provenance=ranking.provenance,
        candidate=retrieved,
        statement_digest=run.output_digest,
        relation=CitationRelation.RETRIEVED_CANDIDATE,
        locator="source graph node",
        method="ceg.ai.citation-reachability-v1",
        method_version=V1,
    )
    proposal = build_proposal(
        candidate,
        novelty,
        ranking,
        run,
        output,
        (citation,),
        (),
        provenance=provenance("ai-integration-proposal"),
        timestamp=NOW,
        method="ceg.ai.citation-gated-proposal-v1",
        method_version=V1,
        authority=AllowAI(),
        provenance_resolver=lineage,
    )

    assert proposal.status is ProposalStatus.PENDING_HUMAN_REVIEW
    assert proposal.candidate.context is context
    assert proposal.task is novelty
    assert proposal.ranking is ranking
    assert proposal.citations[0].candidate is retrieved
    assert proposal.uncertainty is not None
    repository = InMemoryRepositoryAdapter()
    record = Record(
        id=proposal.id,
        version=proposal.version,
        provenance=proposal.provenance,
        timestamp=proposal.timestamp,
        payload=proposal,
    )
    assert repository.append_record(record) is record
    assert repository.record(proposal.id, proposal.version) is record

    context_revision = ResourceRevision(
        context.id,
        context.version,
        context.provenance,
    )
    external = project_resource(
        proposal,
        schema_version=V1,
        fields=JSONObject(
            (
                Field("citation_count", len(proposal.citations)),
                Field("status", proposal.status.value),
            )
        ),
        context=context_revision,
        epistemic=EpistemicDTO(
            state=proposal.status.value,
            method=proposal.method,
            method_version=proposal.method_version,
            context=context_revision,
            representation=JSONObject(
                (Field("requires_human_review", proposal.requires_human_review),)
            ),
            uncertainty=proposal.uncertainty.reason,
        ),
        uncertainty=proposal.uncertainty.reason,
        links=(
            ResourceLink(
                "ranking",
                ResourceRevision(
                    ranking.id,
                    ranking.version,
                    ranking.provenance,
                ),
            ),
            ResourceLink(
                "task",
                ResourceRevision(
                    novelty.id,
                    novelty.version,
                    novelty.provenance,
                ),
            ),
        ),
    )

    assert external.id == proposal.id
    assert external.version == proposal.version
    assert external.provenance == proposal.provenance
    assert external.context == context_revision
    assert external.epistemic is not None
    assert external.epistemic.state == ProposalStatus.PENDING_HUMAN_REVIEW.value
    assert external.epistemic.method_version == proposal.method_version
    assert external.uncertainty == proposal.uncertainty.reason
    assert tuple(link.target.id for link in external.links) == (
        ranking.id,
        novelty.id,
    )
