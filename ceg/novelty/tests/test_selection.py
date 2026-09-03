"""ADR 0021 version-pinned retrieval-to-novelty selection regressions."""

from dataclasses import replace

import pytest
from conftest import NOW, activity, candidate, prov
from core import (
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    StaleVersionError,
    Version,
)
from graph import Graph, Node
from reasoning import CompositeAssessment, CompositeStatus
from retrieval import Query, RetrievalActivity, retrieve

from novelty import (
    NoveltyClass,
    PriorSelectionActivity,
    SelectionCoverage,
    Uncertainty,
    assess_selected_novelty,
    select_priors,
)


def selection_activity(
    *, provenance=None, value: str = "select-priors", uncertainty=None
) -> PriorSelectionActivity:
    return PriorSelectionActivity(
        id=Id(IdKind.ACTIVITY, value),
        version=Version(1),
        provenance=provenance or prov(f"activity:{value}"),
        timestamp=NOW,
        method="ceg.novelty.resolve-retrieval-v1",
        uncertainty=uncertainty,
    )


def retrieval_activity(*, provenance=None) -> RetrievalActivity:
    return RetrievalActivity(
        id=Id(IdKind.ACTIVITY, "retrieve-priors"),
        version=Version(1),
        provenance=provenance or prov("activity:retrieve-priors"),
        timestamp=NOW,
        method="lexical-recall-v1",
    )


def query(*, max_candidates: int = 10) -> Query:
    return Query(
        id=Id(IdKind.QUERY, "query-priors"),
        version=Version(1),
        provenance=prov("query:priors"),
        timestamp=NOW,
        terms=("lion",),
        max_candidates=max_candidates,
    )


def graph_for(*priors, unrelated: bool = False) -> Graph:
    nodes = tuple(
        Node(
            id=Id(IdKind.NODE, f"node-{index}"),
            version=Version(index + 1),
            provenance=prov(f"node:{index}"),
            timestamp=NOW,
            label="lion prior",
            entity=prior.id,
            entity_version=prior.claim_version,
        )
        for index, prior in enumerate(priors)
    )
    if unrelated:
        nodes += (
            Node(
                id=Id(IdKind.NODE, "node-unrelated"),
                version=Version(1),
                provenance=prov("node:unrelated"),
                timestamp=NOW,
                label="astronomy",
            ),
        )
    return Graph(
        id=Id(IdKind.GRAPH, "prior-graph"),
        version=Version(4),
        provenance=prov("graph:priors"),
        timestamp=NOW,
        nodes=nodes,
        edges=(),
    )


def selection_for(*priors, max_candidates: int = 10, reasoning=()):
    retrieval_query = query(max_candidates=max_candidates)
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(*priors), retrieval_query, recall_activity)
    selection = select_priors(
        ranking,
        retrieval_query,
        recall_activity,
        tuple(priors[:max_candidates]),
        reasoning,
        selection_activity(),
    )
    return selection


def reasoning_for(prior) -> CompositeAssessment:
    return CompositeAssessment(
        id=Id(IdKind.RESULT, "reasoning-prior"),
        version=Version(1),
        provenance=prov("reasoning:prior"),
        timestamp=NOW,
        request=Id(IdKind.QUERY, "reasoning-request"),
        request_version=Version(1),
        target=prior.id,
        target_version=prior.claim_version,
        context=prior.context,
        results=(),
        status=CompositeStatus.COMPLETE,
        missing=(),
        activity=Id(IdKind.ACTIVITY, "reasoning-activity"),
        method="reasoning-composite-v1",
    )


def test_complete_selection_preserves_every_retrieval_source_revision():
    prior = candidate("prior", "lion lives in Africa", claim_version=Version(3))
    selected = selection_for(prior)

    assert selected.coverage is SelectionCoverage.COMPLETE
    assert selected.query == query()
    assert selected.retrieval_activity == retrieval_activity()
    assert selected.ranking.graph_version == Version(4)
    assert selected.ranking.graph_provenance == prov("graph:priors")
    assert selected.ranking.index.graph_version == Version(4)
    resolved = selected.resolved[0]
    assert resolved.prior == prior
    assert resolved.retrieval.node == Id(IdKind.NODE, "node-0")
    assert resolved.retrieval.node_version == Version(1)
    assert resolved.retrieval.node_provenance == prov("node:0")
    assert resolved.retrieval.entity == prior.id
    assert resolved.retrieval.entity_version == Version(3)


def test_reasoning_payload_is_retained_without_reinterpretation():
    prior = candidate("prior")
    reasoning = reasoning_for(prior)
    selected = selection_for(prior, reasoning=(reasoning,))
    assert selected.reasoning == (reasoning,)
    assert selected.reasoning[0].status is CompositeStatus.COMPLETE


def test_selection_activity_uncertainty_is_preserved():
    prior = candidate("prior")
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(prior), retrieval_query, recall_activity)
    note = Uncertainty("claim resolver used a bounded registry")
    selected = select_priors(
        ranking,
        retrieval_query,
        recall_activity,
        (prior,),
        (),
        selection_activity(uncertainty=note),
    )
    assert selected.uncertainty is note


def test_empty_recall_is_explicit_empty_coverage():
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(unrelated=True), retrieval_query, recall_activity)
    selected = select_priors(
        ranking,
        retrieval_query,
        recall_activity,
        (),
        (),
        selection_activity(),
    )
    assert selected.coverage is SelectionCoverage.EMPTY
    result = assess_selected_novelty(candidate("new"), selected, activity())
    assert result.classification is NoveltyClass.ABSTAIN
    assert result.prior_selection is selected


def test_truncated_recall_always_abstains_even_for_retained_duplicate():
    first = candidate("first", "same")
    second = candidate("second", "other")
    selected = selection_for(first, second, max_candidates=1)
    assert selected.coverage is SelectionCoverage.TRUNCATED
    assert selected.ranking.total_matches == 2

    result = assess_selected_novelty(candidate("new", "same"), selected, activity())
    assert result.comparisons[0].relation.value == "duplicate"
    assert result.classification is NoveltyClass.ABSTAIN
    assert "truncated" in result.uncertainty.reason  # type: ignore[union-attr]


def test_selected_assessment_embeds_exact_trace_and_is_deterministic():
    prior = candidate("prior", "same")
    selected = selection_for(prior)
    proposed = candidate("new", "same")
    novelty_activity = activity()
    first = assess_selected_novelty(proposed, selected, novelty_activity)
    second = assess_selected_novelty(proposed, selected, novelty_activity)
    assert first == second
    assert first.prior_selection == selected
    assert first.classification is NoveltyClass.DUPLICATE
    assert first.priors == (prior.id,)
    assert first.prior_versions == (prior.claim_version,)


def test_missing_claim_record_is_typed_failure():
    prior = candidate("prior")
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(prior), retrieval_query, recall_activity)
    with pytest.raises(MalformedInputError, match="no claim record"):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (),
            (),
            selection_activity(),
        )


def test_stale_claim_record_is_typed_failure():
    pinned = candidate("prior", claim_version=Version(2))
    stale = candidate("prior", claim_version=Version(1))
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(pinned), retrieval_query, recall_activity)
    with pytest.raises(StaleVersionError):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (stale,),
            (),
            selection_activity(),
        )


def test_missing_or_non_claim_entity_mapping_is_rejected():
    retrieval_query = query()
    recall_activity = retrieval_activity()
    structural = Graph(
        id=Id(IdKind.GRAPH, "structural"),
        version=Version(1),
        provenance=prov("graph:structural"),
        timestamp=NOW,
        nodes=(
            Node(
                id=Id(IdKind.NODE, "structural-node"),
                version=Version(1),
                provenance=prov("node:structural"),
                timestamp=NOW,
                label="lion",
            ),
        ),
        edges=(),
    )
    ranking = retrieve(structural, retrieval_query, recall_activity)
    with pytest.raises(MalformedInputError, match="entity mapping"):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (),
            (),
            selection_activity(),
        )


def test_two_nodes_mapping_to_one_claim_is_adversarial():
    prior = candidate("prior")
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(prior, prior), retrieval_query, recall_activity)
    with pytest.raises(AdversarialInputError, match="same claim"):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (prior,),
            (),
            selection_activity(),
        )


def test_unrelated_reasoning_result_is_rejected():
    prior = candidate("prior")
    unrelated = candidate("unrelated")
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(prior), retrieval_query, recall_activity)
    with pytest.raises(MalformedInputError, match="reasoning results"):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (prior,),
            (reasoning_for(unrelated),),
            selection_activity(),
        )


def test_coverage_cannot_be_forged():
    selected = selection_for(candidate("prior"))
    with pytest.raises(MalformedInputError, match="derived"):
        replace(selected, coverage=SelectionCoverage.TRUNCATED)


def test_selection_activity_provenance_must_be_distinct():
    prior = candidate("prior")
    retrieval_query = query()
    recall_activity = retrieval_activity()
    ranking = retrieve(graph_for(prior), retrieval_query, recall_activity)
    with pytest.raises(MalformedInputError, match="distinct"):
        select_priors(
            ranking,
            retrieval_query,
            recall_activity,
            (prior,),
            (),
            selection_activity(provenance=ranking.graph_provenance),
        )


def test_assessment_rejects_selection_provenance_reuse():
    selected = selection_for(candidate("prior"))
    with pytest.raises(MalformedInputError, match="distinct"):
        assess_selected_novelty(
            candidate("new"),
            selected,
            activity(provenance=selected.provenance),
        )


def test_assessment_rejects_wrong_selection_type():
    with pytest.raises(MalformedInputError, match="PriorSelection"):
        assess_selected_novelty(candidate("new"), "bad", activity())  # type: ignore[arg-type]
