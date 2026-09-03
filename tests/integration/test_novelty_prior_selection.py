"""ADR 0021 retrieval-plus-novelty and durable trace integration."""

from dataclasses import fields, is_dataclass
from datetime import datetime, timezone

import pytest
from context import (
    CompatibilityResult,
    Context,
    ContextRelation,
    Dimension,
)
from context import (
    Uncertainty as ContextUncertainty,
)
from core import (
    Id,
    IdKind,
    MissingProvenanceError,
    ProvenanceRef,
    UnsupportedSemanticsError,
    Version,
)
from graph import Graph, Node
from novelty import (
    Candidate as NoveltyCandidate,
)
from novelty import (
    Comparison,
    ComparisonRelation,
    NoveltyActivity,
    NoveltyAssessment,
    NoveltyClass,
    PriorSelection,
    PriorSelectionActivity,
    ResolvedPrior,
    SelectionCoverage,
    assess_selected_novelty,
    select_priors,
)
from novelty import (
    Uncertainty as NoveltyUncertainty,
)
from ontology import Property, PropertyKind, PropertyStatus
from provenance import AgentRef, InMemoryLineageStore, ProvenanceAnchor
from reasoning import CompositeAssessment, CompositeStatus
from retrieval import Candidate as RetrievalCandidate
from retrieval import (
    IndexVersion,
    Query,
    Ranking,
    RetrievalActivity,
    retrieve,
)
from retrieval import (
    Uncertainty as RetrievalUncertainty,
)
from storage import (
    CodecRegistry,
    ExplicitDomainJsonCodec,
    Principal,
    Record,
    RoleAuthorizationPolicy,
    SQLiteRepositoryAdapter,
    StorageAction,
)
from validation import ValidationAction, WorkflowActivity, submit

NOW = datetime(2026, 8, 28, tzinfo=timezone.utc)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def application_codec() -> ExplicitDomainJsonCodec:
    """The explicit application allowlist for the nested selection trace."""

    return ExplicitDomainJsonCodec(
        name="ceg.prior-selection-json",
        version=1,
        types={
            "context.compatibility": CompatibilityResult,
            "context.context": Context,
            "context.dimension": Dimension,
            "context.relation": ContextRelation,
            "context.uncertainty": ContextUncertainty,
            "novelty.assessment": NoveltyAssessment,
            "novelty.candidate": NoveltyCandidate,
            "novelty.class": NoveltyClass,
            "novelty.comparison": Comparison,
            "novelty.comparison-relation": ComparisonRelation,
            "novelty.prior-selection": PriorSelection,
            "novelty.resolved-prior": ResolvedPrior,
            "novelty.selection-coverage": SelectionCoverage,
            "novelty.uncertainty": NoveltyUncertainty,
            "ontology.property": Property,
            "ontology.property-kind": PropertyKind,
            "ontology.property-status": PropertyStatus,
            "reasoning.composite": CompositeAssessment,
            "reasoning.composite-status": CompositeStatus,
            "retrieval.candidate": RetrievalCandidate,
            "retrieval.index": IndexVersion,
            "retrieval.query": Query,
            "retrieval.ranking": Ranking,
            "retrieval.activity": RetrievalActivity,
            "retrieval.uncertainty": RetrievalUncertainty,
        },
    )


def build_trace() -> tuple[NoveltyCandidate, NoveltyAssessment]:
    property_ = Property(
        id=Id(IdKind.ONTOLOGY_PROPERTY, "place"),
        version=Version(2),
        provenance=provenance("ontology-place"),
        timestamp=NOW,
        label="place",
    )
    prior_context = Context(
        id=Id(IdKind.CONTEXT, "prior-context"),
        version=Version(3),
        provenance=provenance("prior-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(property_, "Africa"),),
    )
    proposed_context = Context(
        id=Id(IdKind.CONTEXT, "proposed-context"),
        version=Version(4),
        provenance=provenance("proposed-context-source"),
        timestamp=NOW,
        dimensions=(Dimension(property_, "Africa"),),
    )
    prior = NoveltyCandidate(
        id=Id(IdKind.CLAIM, "prior-claim"),
        version=Version(1),
        provenance=provenance("prior-claim-source"),
        timestamp=NOW,
        claim_version=Version(7),
        proposition="lion inhabits Africa",
        context=prior_context,
    )
    proposed = NoveltyCandidate(
        id=Id(IdKind.CLAIM, "proposed-claim"),
        version=Version(1),
        provenance=provenance("proposed-claim-source"),
        timestamp=NOW,
        claim_version=Version(8),
        proposition="lion inhabits Africa",
        context=proposed_context,
    )
    node = Node(
        id=Id(IdKind.NODE, "prior-node"),
        version=Version(5),
        provenance=provenance("prior-node-source"),
        timestamp=NOW,
        label=prior.proposition,
        entity=prior.id,
        entity_version=prior.claim_version,
    )
    graph = Graph(
        id=Id(IdKind.GRAPH, "prior-graph"),
        version=Version(6),
        provenance=provenance("prior-graph-source"),
        timestamp=NOW,
        nodes=(node,),
        edges=(),
    )
    query = Query(
        id=Id(IdKind.QUERY, "prior-query"),
        version=Version(9),
        provenance=provenance("prior-query-source"),
        timestamp=NOW,
        terms=("lion",),
        max_candidates=10,
    )
    retrieval_activity = RetrievalActivity(
        id=Id(IdKind.ACTIVITY, "prior-retrieval"),
        version=Version(10),
        provenance=provenance("prior-retrieval-activity"),
        timestamp=NOW,
        method="lexical-recall-v1",
    )
    ranking = retrieve(graph, query, retrieval_activity)
    reasoning = CompositeAssessment(
        id=Id(IdKind.RESULT, "prior-reasoning"),
        version=Version(11),
        provenance=provenance("prior-reasoning-source"),
        timestamp=NOW,
        request=Id(IdKind.QUERY, "prior-reasoning-request"),
        request_version=Version(11),
        target=prior.id,
        target_version=prior.claim_version,
        context=prior.context,
        results=(),
        status=CompositeStatus.COMPLETE,
        missing=(),
        activity=Id(IdKind.ACTIVITY, "prior-reasoning-activity"),
        method="lossless-compose-v1",
    )
    selection = select_priors(
        ranking,
        query,
        retrieval_activity,
        (prior,),
        (reasoning,),
        PriorSelectionActivity(
            id=Id(IdKind.ACTIVITY, "prior-resolution"),
            version=Version(12),
            provenance=provenance("prior-resolution-activity"),
            timestamp=NOW,
            method="resolve-retrieved-claims-v1",
        ),
    )
    assessment = assess_selected_novelty(
        proposed,
        selection,
        NoveltyActivity(
            id=Id(IdKind.ACTIVITY, "novelty-assessment"),
            version=Version(13),
            provenance=provenance("novelty-assessment-activity"),
            timestamp=NOW,
            method="exact-context-v1",
            context_provenance=provenance("context-comparison-activity"),
        ),
    )
    return proposed, assessment


def test_retrieval_to_novelty_preserves_lossless_version_pinned_trace():
    _, assessment = build_trace()
    assert assessment.classification is NoveltyClass.DUPLICATE
    selection = assessment.prior_selection
    assert selection is not None
    assert selection.coverage is SelectionCoverage.COMPLETE
    assert selection.ranking.graph_version == Version(6)
    assert selection.ranking.graph_provenance == provenance("prior-graph-source")
    assert selection.query.version == Version(9)
    assert selection.retrieval_activity.version == Version(10)
    assert selection.reasoning[0].version == Version(11)
    resolved = selection.resolved[0]
    assert resolved.retrieval.node_version == Version(5)
    assert resolved.retrieval.node_provenance == provenance("prior-node-source")
    assert resolved.retrieval.entity_version == Version(7)
    assert resolved.prior.claim_version == Version(7)
    assert resolved.prior.context.version == Version(3)


def test_durable_restart_roundtrip_preserves_complete_selection_trace(tmp_path):
    path = tmp_path / "prior-selection.sqlite3"
    _, assessment = build_trace()
    registry = CodecRegistry(application_codec())
    policy = RoleAuthorizationPolicy({"writer": frozenset(StorageAction)})
    principal = Principal("integration-user", ("writer",))
    record = Record(
        id=assessment.id,
        version=assessment.version,
        provenance=assessment.provenance,
        timestamp=assessment.timestamp,
        payload=assessment,
    )

    with (
        SQLiteRepositoryAdapter(
            path,
            principal=principal,
            authorization=policy,
            codecs=registry,
        ) as store,
        store.transaction(),
    ):
        assert store.append_record(record) == record

    restarted_registry = CodecRegistry(application_codec())
    with SQLiteRepositoryAdapter(
        path,
        principal=principal,
        authorization=policy,
        codecs=restarted_registry,
    ) as store:
        restored = store.record(assessment.id, assessment.version)
        assert restored == record
        assert restored is not None
        restored_assessment = restored.payload
        assert restored_assessment == assessment
        assert restored_assessment.prior_selection.reasoning == (  # type: ignore[union-attr]
            assessment.prior_selection.reasoning  # type: ignore[union-attr]
        )

    with (
        SQLiteRepositoryAdapter(
            path,
            principal=principal,
            authorization=policy,
        ) as store,
        pytest.raises(UnsupportedSemanticsError),
    ):
        store.record(assessment.id, assessment.version)


def _provenance_refs(value: object) -> tuple[ProvenanceRef, ...]:
    if isinstance(value, ProvenanceRef):
        return (value,)
    if isinstance(value, tuple):
        return tuple(ref for item in value for ref in _provenance_refs(item))
    if is_dataclass(value) and not isinstance(value, type):
        return tuple(
            ref
            for field in fields(value)
            for ref in _provenance_refs(getattr(value, field.name))
        )
    return ()


class AllowSubmit:
    def allows(self, actor, action, subject):
        del actor, subject
        return action is ValidationAction.SUBMIT


def _lineage_for(
    candidate: NoveltyCandidate,
    assessment: NoveltyAssessment,
    *,
    exclude: ProvenanceRef | None = None,
):
    lineage = InMemoryLineageStore()
    author = AgentRef(
        id=Id(IdKind.AGENT, "selection-author"),
        version=Version(1),
        provenance=provenance("selection-author-source"),
        timestamp=NOW,
        agent=Id(IdKind.AGENT, "selection-author"),
        label="selection author",
    )
    workflow_provenance = provenance("selection-submit-activity")
    refs = {
        *_provenance_refs(candidate),
        *_provenance_refs(assessment),
        author.provenance,
        workflow_provenance,
    }
    for reference in sorted(refs, key=lambda item: item.record.value):
        if reference == exclude:
            continue
        lineage.append_anchor(
            ProvenanceAnchor(
                id=reference.record,
                version=Version(1),
                label=reference.record.value,
                timestamp=NOW,
            )
        )
    lineage.append_agent(author)
    activity = WorkflowActivity(
        id=Id(IdKind.ACTIVITY, "selection-submit"),
        version=Version(14),
        provenance=workflow_provenance,
        timestamp=NOW,
        action=ValidationAction.SUBMIT,
        method="submit-selected-novelty-v1",
        actor=author,
    )
    return lineage, author, activity


def test_validation_resolves_every_nested_selection_provenance():
    candidate, assessment = build_trace()
    lineage, author, workflow = _lineage_for(candidate, assessment)
    submission = submit(
        candidate,
        assessment,
        (),
        (),
        None,
        (),
        (author,),
        workflow,
        authority=AllowSubmit(),
        provenance=lineage,
    )
    assert submission.novelty.prior_selection == assessment.prior_selection

    incomplete, author, workflow = _lineage_for(
        candidate,
        assessment,
        exclude=provenance("prior-graph-source"),
    )
    with pytest.raises(MissingProvenanceError, match="prior-graph-source"):
        submit(
            candidate,
            assessment,
            (),
            (),
            None,
            (),
            (author,),
            workflow,
            authority=AllowSubmit(),
            provenance=incomplete,
        )
