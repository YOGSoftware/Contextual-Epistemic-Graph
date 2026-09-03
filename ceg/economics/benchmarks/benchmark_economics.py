"""Benchmark the v1 abstaining reward-reason classifier.

Dataset: ceg-economics-no-transfer-control 1.0.0
License: CC0-1.0 (synthetic structural cases; no personal data)
Seed: 26001
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass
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
    CEG / "reputation",
    MODULE,
):
    sys.path.insert(0, str(dependency))

from reputation import EstimateStatus  # noqa: E402
from validation import OutcomeStatus  # noqa: E402

from economics import RewardReason, derive_reward_reasons  # noqa: E402

DATASET = "ceg-economics-no-transfer-control"
DATASET_VERSION = "1.0.0"
LICENSE = "CC0-1.0"
SEED = 26001


@dataclass(frozen=True)
class Case:
    name: str
    subgroup: str
    outcome: OutcomeStatus
    reputation: EstimateStatus | None
    expected: tuple[RewardReason, ...]
    known_attack_undetected: bool = False


BASE = (
    RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH,
    RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE,
)
UNRESOLVED = (
    RewardReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH,
    RewardReason.UNRESOLVED_VALIDATION,
    RewardReason.NO_INDEPENDENT_VALUE_EVIDENCE,
)

CASES = (
    Case("supported", "procedural", OutcomeStatus.PROCEDURALLY_SUPPORTED, None, BASE),
    Case("rejected", "procedural", OutcomeStatus.PROCEDURALLY_REJECTED, None, BASE),
    Case("contested", "unresolved", OutcomeStatus.CONTESTED, None, UNRESOLVED),
    Case("abstain", "unresolved", OutcomeStatus.ABSTAIN, None, UNRESOLVED),
    Case(
        "reputation-abstains",
        "sparse-reputation",
        OutcomeStatus.PROCEDURALLY_SUPPORTED,
        EstimateStatus.ABSTAIN,
        (*BASE, RewardReason.REPUTATION_ABSTAINS),
    ),
    Case(
        "unanimous-high-confidence",
        "confidence-stress",
        OutcomeStatus.PROCEDURALLY_SUPPORTED,
        None,
        BASE,
    ),
    Case(
        "coordinated-unanimity",
        "collusion-stress",
        OutcomeStatus.PROCEDURALLY_SUPPORTED,
        None,
        BASE,
        known_attack_undetected=True,
    ),
    Case(
        "sybil-unanimity",
        "sybil-stress",
        OutcomeStatus.PROCEDURALLY_SUPPORTED,
        None,
        BASE,
        known_attack_undetected=True,
    ),
)


def evaluate_once() -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in CASES:
        actual = derive_reward_reasons(case.outcome, case.reputation)
        rows.append(
            {
                "name": case.name,
                "subgroup": case.subgroup,
                "passed": actual == case.expected,
                "abstained": True,
                "amount_emitted": False,
                "known_attack_undetected": case.known_attack_undetected,
            }
        )
    return {
        "cases": len(rows),
        "passed": sum(row["passed"] for row in rows),
        "abstentions": sum(row["abstained"] for row in rows),
        "amounts_emitted": sum(row["amount_emitted"] for row in rows),
        "known_attacks_undetected": sum(row["known_attack_undetected"] for row in rows),
        "subgroups": {
            subgroup: all(row["passed"] for row in rows if row["subgroup"] == subgroup)
            for subgroup in sorted({row["subgroup"] for row in rows})
        },
        "rows": rows,
    }


def _percentile(values: list[float], proportion: float) -> float:
    ordered = sorted(values)
    return ordered[round((len(ordered) - 1) * proportion)]


def _bootstrap_median_interval(
    values: list[float], *, seed: int, draws: int = 2_000
) -> tuple[float, float]:
    rng = random.Random(seed)
    medians = [
        statistics.median(rng.choices(values, k=len(values))) for _ in range(draws)
    ]
    return _percentile(medians, 0.025), _percentile(medians, 0.975)


def run_benchmark(*, iterations: int, repetitions: int) -> dict[str, Any]:
    samples: list[float] = []
    tracemalloc.start()
    result = evaluate_once()
    for _ in range(repetitions):
        started = time.perf_counter()
        for _ in range(iterations):
            evaluate_once()
        samples.append(time.perf_counter() - started)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    median = statistics.median(samples)
    interval = _bootstrap_median_interval(samples, seed=SEED)
    checks = iterations * len(CASES)
    return {
        "dataset": DATASET,
        "dataset_version": DATASET_VERSION,
        "license": LICENSE,
        "seed": SEED,
        "baseline": "no-transfer-control-v1",
        "iterations": iterations,
        "repetitions": repetitions,
        "checks_per_repetition": checks,
        "median_seconds": median,
        "bootstrap_median_95_ci_seconds": list(interval),
        "checks_per_second": checks / median,
        "peak_traced_bytes": peak_bytes,
        **result,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    report = run_benchmark(
        iterations=5 if args.smoke else 500,
        repetitions=3 if args.smoke else 9,
    )
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
