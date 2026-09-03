"""Reproducible synthetic benchmark for the validation v1 workflow.

The fixtures evaluate procedural behavior under honest, noisy, abstaining,
colluding, and conflict-disclosed panels. Synthetic delayed truth is used only
for reviewer confidence calibration; it never changes a validation outcome.
"""

from __future__ import annotations

import argparse
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass
from pathlib import Path

MODULE = Path(__file__).parents[1]
CEG = MODULE.parent
for dependency in (
    CEG / "core",
    CEG / "ontology",
    CEG / "provenance",
    CEG / "context",
    CEG / "evidence",
    CEG / "models",
    CEG / "graph",
    CEG / "reasoning",
    CEG / "reasoning" / "symbolic",
    CEG / "reasoning" / "probabilistic",
    CEG / "reasoning" / "argumentation",
    CEG / "retrieval",
    CEG / "novelty",
    MODULE,
    MODULE / "tests",
):
    sys.path.insert(0, str(dependency))

from conftest import (
    Authority,
    LineageFixture,
    agent,
    policy,
    review_record,
    submission_record,
    workflow_activity,
)

from validation import (
    AssignmentStatus,
    ConflictKind,
    OutcomeStatus,
    Review,
    ReviewVerdict,
    ValidationAction,
    aggregate,
    assign,
)

DATASET_ID = "ceg-validation-procedure"
DATASET_VERSION = "1.0.0"
LICENSE = "CC0-1.0"
SEED = 17_021


@dataclass(frozen=True)
class Scenario:
    subgroup: str
    reviews: tuple[Review, ...]
    expected: OutcomeStatus


def _scenario(
    lineage: LineageFixture,
    submission,
    subgroup: str,
    verdicts: tuple[ReviewVerdict, ...],
) -> Scenario:
    reviews = tuple(
        review_record(
            lineage,
            submission,
            agent(lineage, f"{subgroup}-reviewer-{index}"),
            verdict,
            value=f"{subgroup}-{index}",
            confidence=None if verdict is ReviewVerdict.ABSTAIN else 0.8,
        )
        for index, verdict in enumerate(verdicts)
    )
    if len(reviews) < 2 or set(verdicts) == {ReviewVerdict.ABSTAIN}:
        expected = OutcomeStatus.ABSTAIN
    elif set(verdicts) == {ReviewVerdict.SUPPORTS}:
        expected = OutcomeStatus.PROCEDURALLY_SUPPORTED
    elif set(verdicts) == {ReviewVerdict.REJECTS}:
        expected = OutcomeStatus.PROCEDURALLY_REJECTED
    else:
        expected = OutcomeStatus.CONTESTED
    return Scenario(subgroup, reviews, expected)


def build_fixture():
    lineage = LineageFixture.create()
    submission = submission_record(lineage)
    scenarios = (
        _scenario(
            lineage,
            submission,
            "honest-support",
            (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
        ),
        _scenario(
            lineage,
            submission,
            "honest-reject",
            (ReviewVerdict.REJECTS, ReviewVerdict.REJECTS),
        ),
        # The baseline cannot detect an undisclosed coordinated panel. This is
        # intentionally reported as a known false-procedural-support risk, not
        # hidden by the contract-conformance metric.
        _scenario(
            lineage,
            submission,
            "colluding-undisclosed",
            (ReviewVerdict.SUPPORTS, ReviewVerdict.SUPPORTS),
        ),
        _scenario(
            lineage,
            submission,
            "noisy-disagreement",
            (
                ReviewVerdict.SUPPORTS,
                ReviewVerdict.REJECTS,
                ReviewVerdict.ABSTAIN,
            ),
        ),
        _scenario(
            lineage,
            submission,
            "all-abstain",
            (ReviewVerdict.ABSTAIN, ReviewVerdict.ABSTAIN),
        ),
        _scenario(
            lineage,
            submission,
            "below-quorum",
            (ReviewVerdict.SUPPORTS,),
        ),
    )
    coordinator = agent(lineage, "benchmark-aggregator")
    activities = tuple(
        workflow_activity(
            lineage,
            ValidationAction.AGGREGATE,
            coordinator,
            f"benchmark-{index}",
        )
        for index in range(len(scenarios))
    )
    conflicted = assign(
        submission,
        agent(lineage, "conflicted-reviewer"),
        (ConflictKind.COLLABORATION,),
        True,
        workflow_activity(
            lineage, ValidationAction.ASSIGN, coordinator, "conflict-disclosure"
        ),
        authority=Authority(),
        provenance=lineage.store,
    )
    return lineage, submission, scenarios, activities, conflicted


def _evaluate_once(fixture) -> tuple[int, int, dict[str, bool]]:
    lineage, submission, scenarios, activities, conflicted = fixture
    checks: dict[str, bool] = {}
    abstentions = 0
    for scenario, activity in zip(scenarios, activities):
        outcome = aggregate(
            submission,
            scenario.reviews,
            policy(),
            activity,
            authority=Authority(),
            provenance=lineage.store,
        )
        checks[scenario.subgroup] = outcome.status is scenario.expected
        abstentions += outcome.status is OutcomeStatus.ABSTAIN
    checks["conflict-disclosure"] = conflicted.status is AssignmentStatus.EXCLUDED
    return sum(checks.values()), abstentions, checks


def _brier_score() -> float:
    # Synthetic delayed outcomes. Confidence is interpreted as probability the
    # review's own directional verdict is correct; abstentions are excluded.
    forecasts_and_truth = ((0.8, 1), (0.7, 1), (0.8, 0), (0.6, 0))
    return statistics.fmean(
        (forecast - truth) ** 2 for forecast, truth in forecasts_and_truth
    )


def _bootstrap_interval(values: list[float], *, samples: int) -> tuple[float, float]:
    rng = random.Random(SEED)
    medians = sorted(
        statistics.median(rng.choices(values, k=len(values))) for _ in range(samples)
    )
    low = medians[int(0.025 * (samples - 1))]
    high = medians[int(0.975 * (samples - 1))]
    return low, high


def run(*, cases: int, repetitions: int, bootstrap_samples: int) -> dict[str, object]:
    fixture = build_fixture()
    passed, abstentions, checks = _evaluate_once(fixture)
    timings: list[float] = []
    tracemalloc.start()
    for _ in range(repetitions):
        start = time.perf_counter()
        for _ in range(cases):
            _evaluate_once(fixture)
        timings.append((time.perf_counter() - start) * 1_000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    median_ms = statistics.median(timings)
    low, high = _bootstrap_interval(timings, samples=bootstrap_samples)
    return {
        "dataset": DATASET_ID,
        "version": DATASET_VERSION,
        "license": LICENSE,
        "seed": SEED,
        "contract_passed": passed,
        "contract_total": len(checks),
        "checks": checks,
        "abstaining_scenarios": abstentions,
        "undetected_collusion_scenarios": 1,
        "brier_score": _brier_score(),
        "cases_per_repetition": cases * len(checks),
        "repetitions": repetitions,
        "median_ms": median_ms,
        "median_95_interval_ms": (low, high),
        "throughput_checks_per_second": cases * len(checks) / (median_ms / 1_000),
        "peak_traced_bytes": peak,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    result = run(
        cases=20 if args.smoke else 500,
        repetitions=3 if args.smoke else 9,
        bootstrap_samples=200 if args.smoke else 2_000,
    )
    for key, value in result.items():
        print(f"{key}: {value}")
    if result["contract_passed"] != result["contract_total"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
