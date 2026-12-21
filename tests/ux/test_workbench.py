from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest
from context import ContextRelation
from core import CoreError

from ceg import (
    CEG,
    AnalysisStatus,
    ClaimContextMissingError,
    ClaimNotFoundError,
    DatasetFormatError,
    ResearchInputError,
    StaleClaimRevisionError,
)

DATASET = Path(__file__).parents[2] / "examples" / "data" / "contextual_mechanics.json"


def test_primary_researcher_journey_preserves_revisions_and_provenance(
    tmp_path: Path,
) -> None:
    database = tmp_path / "journey.sqlite3"
    with CEG(database, provenance_label="journey") as ceg:
        entity = ceg.create_entity("A treatment", entity_id="treatment")
        first = ceg.submit_claim(
            subject=entity,
            predicate="changes",
            object="a measured outcome",
            claim_id="treatment-outcome",
        )
        contextualized = ceg.add_context(
            first,
            {"population": "registered cohort"},
            definitions={"population": "Participants included in the analysis."},
        )
        ceg.add_evidence(
            contextualized,
            source="synthetic:trial-table",
            observation="The reported estimate differed from the null value.",
            direction="support",
        )
        latest = ceg.get_claim(first)
        assert latest.version > first.version
        assert latest.subject_entity == entity.id
        assert len(ceg.claim_history(first)) == 3
        assert ceg.provenance_of(latest).anchors[-1].label == "journey"
        assert ceg.analyze(latest).status is AnalysisStatus.UNVERIFIED

    with CEG(database, provenance_label="journey") as reopened:
        restored = reopened.get_claim("treatment-outcome")
        assert restored == latest
        assert len(reopened.claim_history(restored)) == 3


def test_fixture_covers_context_source_dependency_and_revision_cases() -> None:
    with CEG() as ceg:
        dataset = ceg.load_dataset(DATASET)
        original = dataset.claim("newtonian-macro")
        duplicate = dataset.claim("newtonian-duplicate")
        missing = dataset.claim("missing-context")
        derived = dataset.claim("relativistic-correction")
        positive = dataset.claim("universal-exactness")
        negative = dataset.claim("not-universal-exactness")

        assert dataset.version == "1.0.0"
        assert dataset.license == "CC0-1.0"
        assert original.statement == duplicate.statement
        assert ceg.compare_claim_contexts(original, duplicate).relation is (
            ContextRelation.COMPATIBLE
        )
        assert original.evidence[1].evidence.link.copies == (
            original.evidence[0].evidence.id
        )
        assert derived.dependencies == (original.ref,)
        assert missing.context is None
        assert positive.predicate == "is exactly valid in"
        assert negative.predicate == "is not exactly valid in"
        assert ceg.compare_claim_contexts(positive, negative).relation is (
            ContextRelation.COMPATIBLE
        )
        assert len(ceg.claim_history(dataset.claim("epistemic-revision"))) == 4


def test_context_mismatch_is_not_exposed_as_contradiction() -> None:
    with CEG() as ceg:
        dataset = ceg.load_dataset(DATASET)
        result = ceg.compare_claim_contexts(
            dataset.claim("heliocentric"), dataset.claim("geocentric-frame")
        )
        assert result.relation is ContextRelation.CONTEXT_MISMATCH


def test_retrieval_and_analysis_explain_limits() -> None:
    with CEG() as ceg:
        dataset = ceg.load_dataset(DATASET)
        search = ceg.query("Newtonian low velocity")
        analysis = ceg.analyze(dataset.claim("newtonian-macro"))
        assert search.claims
        assert "not truth" in search.explain()
        assert "not truth labels" in analysis.explain()


def test_conditional_reasoning_never_becomes_established() -> None:
    with CEG() as ceg:
        claim = ceg.submit_claim(subject="A", predicate="implies", object="B")
        claim = ceg.add_context(
            claim,
            {"scope": "fixture"},
            definitions={"scope": "The domain of the inference."},
        )
        ceg.reason(
            claim,
            target="b",
            facts=("a",),
            rules=(("a-to-b", ("a",), "b"),),
        )
        assert ceg.analyze(claim).status is AnalysisStatus.CONDITIONAL


@pytest.mark.parametrize(
    ("action", "error", "guidance"),
    [
        (lambda ceg: ceg.get_claim("absent"), ClaimNotFoundError, "claims()"),
        (
            lambda ceg: ceg.compare_claim_contexts(
                ceg.submit_claim(subject="A", predicate="is", object="B"),
                ceg.submit_claim(subject="C", predicate="is", object="D"),
            ),
            ClaimContextMissingError,
            "add_context()",
        ),
        (
            lambda ceg: ceg.submit_claim(subject="", predicate="is", object="B"),
            ResearchInputError,
            "non-empty",
        ),
    ],
)
def test_expected_errors_are_typed_and_actionable(
    action: Callable[[CEG], object], error: type[CoreError], guidance: str
) -> None:
    with CEG() as ceg:
        with pytest.raises(error, match=r".") as captured:
            action(ceg)
        assert guidance in str(captured.value)


def test_stale_research_claim_cannot_be_revised() -> None:
    with CEG() as ceg:
        first = ceg.submit_claim(subject="A", predicate="is", object="B")
        ceg.add_context(
            first,
            {"scope": "test"},
            definitions={"scope": "Test scope."},
        )
        with pytest.raises(StaleClaimRevisionError, match="get_claim"):
            ceg.add_evidence(first, source="source", observation="observation")


def test_fixture_validation_precedes_workbench_writes(tmp_path: Path) -> None:
    malformed = tmp_path / "malformed.json"
    malformed.write_text(
        json.dumps(
            {
                "metadata": {
                    "id": "bad-fixture",
                    "version": "1.0.0",
                    "license": "CC0-1.0",
                    "description": "Invalid direction regression fixture.",
                },
                "claims": [
                    {
                        "handle": "claim",
                        "subject": "A",
                        "predicate": "is",
                        "object": "B",
                        "evidence": [
                            {
                                "handle": "evidence",
                                "source": "source",
                                "observation": "observation",
                                "direction": "truthy",
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with CEG() as ceg:
        with pytest.raises(DatasetFormatError, match="unknown direction"):
            ceg.load_dataset(malformed)
        assert ceg.claims() == ()


def test_reopen_recovers_nested_ids_and_atomic_rollback(tmp_path: Path) -> None:
    database = tmp_path / "serials.sqlite3"
    with CEG(database) as graph:
        graph.submit_claim(subject="a", predicate="is", object="b", claim_id="topic")
        graph.add_context("topic", {"scope": "fixture"})
        for i in range(3):
            graph.add_evidence("topic", source=str(i), observation="result")
    with (
        pytest.raises(RuntimeError, match="rollback"),
        CEG.atomic(database, provenance_label="study") as (graph, _),
    ):
        graph.add_evidence("topic", source="extra", observation="discard")
        raise RuntimeError("rollback")
    with CEG(database) as graph:
        assert len(graph.get_claim("topic").evidence) == 3
        graph.add_evidence("topic", source="extra", observation="saved")
        assert len({b.evidence.id for b in graph.get_claim("topic").evidence}) == 4
