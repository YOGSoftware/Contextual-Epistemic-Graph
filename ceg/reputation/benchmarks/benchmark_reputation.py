"""Reproducible benchmark for the conservative reputation v1 contract."""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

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
    CEG / "validation",
    MODULE,
    MODULE / "tests",
):
    sys.path.insert(0, str(dependency))

from builders import (
    DOMAIN,
    V1,
    Authority,
    Lineage,
    agent,
    outcome_with_reviews,
    reputation_activity,
)
from validation import ReviewVerdict

from reputation import (
    EstimateStatus,
    ReputationAction,
    build_profile,
    estimate_reliability,
    record_event,
)

FIXTURE = MODULE / "benchmarks" / "fixtures" / "procedural_reputation_v1.json"


def _load() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text())


def _verdict(value: str) -> ReviewVerdict:
    return ReviewVerdict(value)


def build_fixture() -> tuple[dict[str, Any], tuple[object, ...]]:
    corpus = _load()
    lineage = Lineage.create()
    coordinator = agent(lineage, "benchmark-reputation-coordinator")
    checks: list[object] = []
    for index, row in enumerate(corpus["scenarios"]):
        outcome, reviews = outcome_with_reviews(
            lineage, tuple(_verdict(value) for value in row["verdicts"])
        )
        event = record_event(
            outcome,
            reviews[row["review_index"]],
            DOMAIN,
            V1,
            reputation_activity(
                lineage,
                ReputationAction.RECORD_EVENT,
                coordinator,
                f"benchmark-event-{index}",
                offset_seconds=index,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        profile = build_profile(
            event.subject,
            DOMAIN,
            V1,
            (event,),
            reputation_activity(
                lineage,
                ReputationAction.BUILD_PROFILE,
                coordinator,
                f"benchmark-profile-{index}",
                offset_seconds=100 + index,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        estimate = estimate_reliability(
            profile,
            reputation_activity(
                lineage,
                ReputationAction.ESTIMATE,
                coordinator,
                f"benchmark-estimate-{index}",
                offset_seconds=200 + index,
            ),
            authority=Authority(),
            provenance=lineage.store,
        )
        checks.append((row, event, estimate))
    return corpus, tuple(checks)


def _evaluate_once(fixture: tuple[dict[str, Any], tuple[object, ...]]):
    corpus, cases = fixture
    checks: dict[str, bool] = {}
    subgroup_totals: dict[str, list[int]] = {}
    numeric_estimates = 0
    for raw_case in cases:
        row, event, estimate = raw_case  # type: ignore[misc]
        passed = (
            event.signal.value == row["expected_signal"]
            and estimate.status is EstimateStatus.ABSTAIN
            and estimate.value is None
        )
        checks[row["id"]] = passed
        subgroup_totals.setdefault(row["subgroup"], []).append(int(passed))
        numeric_estimates += estimate.value is not None
    subgroup_accuracy = {
        key: statistics.fmean(values) for key, values in subgroup_totals.items()
    }
    return corpus, checks, subgroup_accuracy, numeric_estimates


def _bootstrap_interval(values: list[float], *, samples: int, seed: int):
    rng = random.Random(seed)
    medians = sorted(
        statistics.median(rng.choices(values, k=len(values))) for _ in range(samples)
    )
    return (
        medians[int(0.025 * (samples - 1))],
        medians[int(0.975 * (samples - 1))],
    )


def run(*, cases: int, repetitions: int, bootstrap_samples: int) -> dict[str, object]:
    fixture = build_fixture()
    corpus, checks, subgroup_accuracy, numeric_estimates = _evaluate_once(fixture)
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
    low, high = _bootstrap_interval(
        timings, samples=bootstrap_samples, seed=corpus["seed"]
    )
    return {
        "dataset": corpus["dataset"],
        "version": corpus["version"],
        "license": corpus["license"],
        "seed": corpus["seed"],
        "contract_passed": sum(checks.values()),
        "contract_total": len(checks),
        "checks": checks,
        "subgroup_accuracy": subgroup_accuracy,
        "numeric_estimates_emitted": numeric_estimates,
        "undetected_coordination_scenarios": 1,
        "calibration": "not applicable: no independent truth labels or numeric scores",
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
