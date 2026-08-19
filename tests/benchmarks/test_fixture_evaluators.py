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
    assert len(results) == 31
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
