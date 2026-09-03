"""Golden fixture evaluation and false-conflict regression tests."""

from pathlib import Path

from benchmarks.evaluators import evaluate
from benchmarks.fixture_contract import load_manifest

FIXTURE_ROOT = Path(__file__).parents[2] / "benchmarks" / "fixtures"


def evaluations():
    return tuple(
        evaluate(case)
        for corpus in load_manifest(FIXTURE_ROOT / "manifest.json")
        for case in corpus.cases
    )


def test_every_golden_case_matches_public_contract_and_preserves_boundaries():
    results = evaluations()
    assert len(results) == 53
    assert all(result.correct for result in results)
    assert all(not result.preservation_failures for result in results)


def test_context_false_conflict_risk_is_explicit_and_stable():
    flagged = tuple(
        result.case_id for result in evaluations() if result.false_conflict_risk
    )
    assert flagged == (
        "reference-frame-apparent-conflict",
        "jurisdiction-distinct-scope",
        "temporal-distinct-scope",
    )


def test_each_reused_module_contract_covers_abstention_or_structural_edge_cases():
    results = evaluations()
    assert any(item.module == "models" and item.abstained for item in results)
    assert any(item.module == "evidence" and item.abstained for item in results)
    assert any(item.module == "graph" and item.subgroup == "cyclic" for item in results)
    assert any(item.module == "retrieval" and item.abstained for item in results)
    assert any(
        item.module == "retrieval" and item.subgroup == "resource-limit"
        for item in results
    )


def test_retrieval_recall_at_k_exposes_known_lexical_failures():
    results = {
        item.case_id: item for item in evaluations() if item.module == "retrieval"
    }
    assert results["exact-token-recall"].recall_at_k == 1.0
    assert results["morphology-false-negative"].recall_at_k == 0.5
    assert results["semantic-paraphrase-false-negative"].recall_at_k == 0.0
    assert results["semantic-paraphrase-false-negative"].abstained
    assert results["candidate-cap-truncation"].recall_at_k == 2 / 3
    assert results["valid-empty-result"].recall_at_k is None
    assert results["valid-empty-result"].abstained


def test_retrieval_resource_failure_is_not_an_epistemic_abstention():
    result = next(
        item for item in evaluations() if item.case_id == "derived-index-resource-limit"
    )
    assert result.observed == "resource_limit"
    assert result.correct
    assert not result.abstained


def test_novelty_abstains_on_unsupported_semantics_without_false_novelty():
    results = {item.case_id: item for item in evaluations() if item.module == "novelty"}
    assert results["semantic-paraphrase"].observed == "abstain"
    assert results["new-claim-unproven"].observed == "abstain"
    assert all(item.observed != "novel_claim" for item in results.values())
    assert results["exact-duplicate"].reference_correct is True
    assert results["context-refinement"].reference_correct is True


def test_novelty_resource_failure_is_not_epistemic_abstention():
    result = next(
        item for item in evaluations() if item.case_id == "prior-resource-limit"
    )
    assert result.observed == "resource_limit"
    assert result.correct
    assert not result.abstained


def test_selected_novelty_corpus_preserves_coverage_and_conservative_abstention():
    results = {item.case_id: item for item in evaluations()}
    assert results["selected-complete-duplicate"].observed == "duplicate"
    assert results["selected-complete-duplicate"].recall_at_k == 1.0
    assert results["selected-truncated-abstention"].observed == "abstain"
    assert results["selected-truncated-abstention"].recall_at_k == 0.5
    assert results["selected-empty-abstention"].observed == "abstain"
    assert results["selected-empty-abstention"].recall_at_k is None
