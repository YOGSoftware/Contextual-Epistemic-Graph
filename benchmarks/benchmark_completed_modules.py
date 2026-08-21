"""Reproducible benchmark over shared completed-module fixture corpora."""

from __future__ import annotations

import json
import platform
import random
import statistics
import time
import tracemalloc
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path

from benchmarks.evaluators import Evaluation, evaluate
from benchmarks.fixture_contract import FixtureCorpus, load_manifest

CASES_PER_REPETITION = 500
REPETITIONS = 9
BOOTSTRAP_SAMPLES = 2_000
SEED = 17017
FIXTURES = Path(__file__).parent / "fixtures" / "manifest.json"


def _run_cases(corpus: FixtureCorpus, count: int) -> tuple[Evaluation, ...]:
    return tuple(
        evaluate(corpus.cases[index % len(corpus.cases)]) for index in range(count)
    )


def _timed(operation: Callable[[], object]) -> float:
    started = time.perf_counter_ns()
    operation()
    return (time.perf_counter_ns() - started) / 1_000_000


def _summary(samples: list[float], rng: random.Random) -> dict[str, float]:
    medians = sorted(
        statistics.median([rng.choice(samples) for _ in samples])
        for _ in range(BOOTSTRAP_SAMPLES)
    )
    median = statistics.median(samples)
    return {
        "median_ms": round(median, 3),
        "p95_ms": round(max(samples), 3),
        "median_95ci_low_ms": round(medians[int(0.025 * len(medians))], 3),
        "median_95ci_high_ms": round(medians[int(0.975 * len(medians))], 3),
        "throughput_per_second": round(CASES_PER_REPETITION / (median / 1_000), 1),
    }


def _peak_bytes(operation: Callable[[], object]) -> int:
    tracemalloc.start()
    operation()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def _quality(evaluations: tuple[Evaluation, ...]) -> dict[str, object]:
    by_subgroup: dict[str, list[Evaluation]] = defaultdict(list)
    for evaluation in evaluations:
        by_subgroup[evaluation.subgroup].append(evaluation)
    non_conflicting = tuple(
        evaluation
        for evaluation in evaluations
        if evaluation.module == "context"
        and evaluation.expected != "underspecified"
        and evaluation.subgroup
        in {"aligned", "refinement", "distinct-scope", "overlap"}
    )
    false_conflicts = tuple(
        evaluation for evaluation in non_conflicting if evaluation.false_conflict_risk
    )
    retrieval_judgments = tuple(
        evaluation
        for evaluation in evaluations
        if evaluation.module == "retrieval" and evaluation.recall_at_k is not None
    )
    retrieval_false_negative_empties = tuple(
        evaluation
        for evaluation in retrieval_judgments
        if evaluation.relevant_count > 0 and evaluation.retrieved_count == 0
    )
    novelty_cases = tuple(
        evaluation
        for evaluation in evaluations
        if evaluation.module == "novelty" and evaluation.resolved is not None
    )
    novelty_resolved = tuple(
        evaluation for evaluation in novelty_cases if evaluation.resolved
    )
    novelty_judged_resolved = tuple(
        evaluation
        for evaluation in novelty_resolved
        if evaluation.reference_correct is not None
    )
    return {
        "case_count": len(evaluations),
        "accuracy": sum(item.correct for item in evaluations) / len(evaluations),
        "abstention_rate": sum(item.abstained for item in evaluations)
        / len(evaluations),
        "preservation_failure_count": sum(
            bool(item.preservation_failures) for item in evaluations
        ),
        "subgroup_accuracy": {
            subgroup: sum(item.correct for item in items) / len(items)
            for subgroup, items in sorted(by_subgroup.items())
        },
        "naive_false_conflict_risk": (
            {
                "eligible_non_conflicting_cases": len(non_conflicting),
                "flagged_context_mismatches": len(false_conflicts),
                "rate": len(false_conflicts) / len(non_conflicting),
                "case_ids": [item.case_id for item in false_conflicts],
                "interpretation": (
                    "Risk if a downstream consumer incorrectly equates "
                    "CONTEXT_MISMATCH with claim contradiction"
                ),
            }
            if non_conflicting
            else None
        ),
        "retrieval_quality": (
            {
                "judged_query_count": len(retrieval_judgments),
                "mean_recall_at_k": sum(
                    evaluation.recall_at_k or 0.0 for evaluation in retrieval_judgments
                )
                / len(retrieval_judgments),
                "perfect_recall_rate": sum(
                    evaluation.recall_at_k == 1.0 for evaluation in retrieval_judgments
                )
                / len(retrieval_judgments),
                "false_negative_empty_rate": len(retrieval_false_negative_empties)
                / len(retrieval_judgments),
                "false_negative_empty_case_ids": [
                    evaluation.case_id
                    for evaluation in retrieval_false_negative_empties
                ],
                "interpretation": (
                    "Recall quality over curated relevance judgments; match score "
                    "is not probability or truth"
                ),
            }
            if retrieval_judgments
            else None
        ),
        "novelty_quality": (
            {
                "semantic_case_count": len(novelty_cases),
                "coverage": len(novelty_resolved) / len(novelty_cases),
                "abstention_rate": sum(item.abstained for item in novelty_cases)
                / len(novelty_cases),
                "selective_accuracy": (
                    sum(
                        item.reference_correct is True
                        for item in novelty_judged_resolved
                    )
                    / len(novelty_judged_resolved)
                    if novelty_judged_resolved
                    else None
                ),
                "false_novel_claim_count": sum(
                    item.observed == "novel_claim"
                    and item.reference_label != "novel_claim"
                    for item in novelty_cases
                ),
                "interpretation": (
                    "Coverage and accuracy are separate: unsupported semantic "
                    "relations abstain instead of turning text inequality into novelty"
                ),
            }
            if novelty_cases
            else None
        ),
        "failures": [
            {
                "case_id": item.case_id,
                "observed": item.observed,
                "expected": item.expected,
                "preservation_failures": item.preservation_failures,
            }
            for item in evaluations
            if not item.correct or item.preservation_failures
        ],
    }


def main() -> None:
    corpora = load_manifest(FIXTURES)
    rng = random.Random(SEED)
    results: dict[str, object] = {}
    for corpus in corpora:
        module = corpus.metadata.module
        evaluations = tuple(evaluate(case) for case in corpus.cases)
        workload = lambda corpus=corpus: _run_cases(corpus, CASES_PER_REPETITION)
        samples = [_timed(workload) for _ in range(REPETITIONS)]
        results[module] = {
            "dataset": corpus.metadata.dataset_id,
            "dataset_version": corpus.metadata.version,
            "dataset_sha256": corpus.sha256,
            "license": corpus.metadata.license,
            "split": {
                "name": corpus.metadata.split_name,
                "method": corpus.metadata.split_method,
            },
            "annotation_provenance": corpus.metadata.annotation_provenance,
            "quality": _quality(evaluations),
            "performance": _summary(samples, rng),
            "resource_cost": {
                "peak_tracemalloc_bytes": _peak_bytes(workload),
            },
        }
    report = {
        "benchmark": "ceg-completed-module-fixtures-v1",
        "fixture_schema": "ceg.benchmark.fixture.v1",
        "seed": SEED,
        "cases_per_repetition": CASES_PER_REPETITION,
        "repetitions": REPETITIONS,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "results": results,
        "limitations": [
            "Curated structural fixtures are conformance evidence, not population estimates.",
            "No learned model or train/test fitting is used.",
            "False-conflict risk measures a prohibited naive downstream interpretation, not a ContextRelation contract error.",
            "Retrieval relevance judgments are curated structural cases, not a representative query population.",
            "Novelty labels are curated examples; selective accuracy excludes abstentions and is not a population estimate.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
