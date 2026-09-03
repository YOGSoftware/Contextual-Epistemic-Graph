"""Benchmark the conservative governance decision-reason baseline.

Dataset: ceg-governance-manual-ratification 1.0.0
License: CC0-1.0 (synthetic structural cases; no personal data)
Seed: 27001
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
    CEG / "economics",
    MODULE,
):
    sys.path.insert(0, str(dependency))

from governance import (  # noqa: E402
    DecisionReason,
    GovernanceSignal,
    ProposalKind,
    derive_decision_reasons,
)

DATASET = "ceg-governance-manual-ratification"
DATASET_VERSION = "1.0.0"
LICENSE = "CC0-1.0"
SEED = 27001


@dataclass(frozen=True)
class Case:
    name: str
    subgroup: str
    kind: ProposalKind
    signals: tuple[GovernanceSignal, ...]
    expected: tuple[DecisionReason, ...]
    known_capture_undetected: bool = False


MANUAL = DecisionReason.MANUAL_RATIFICATION_REQUIRED

CASES = (
    Case(
        "empty-panel",
        "participation",
        ProposalKind.PROTOCOL,
        (GovernanceSignal.NO_ELIGIBLE_VOTES,),
        (MANUAL, DecisionReason.NO_ELIGIBLE_VOTES),
    ),
    Case(
        "procedural-validation",
        "epistemic-separation",
        ProposalKind.PROTOCOL,
        (GovernanceSignal.PROCEDURAL_VALIDATION_ONLY,),
        (MANUAL, DecisionReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH),
    ),
    Case(
        "ontology-change",
        "compatibility",
        ProposalKind.ONTOLOGY,
        (),
        (MANUAL, DecisionReason.ONTOLOGY_COMPATIBILITY_REVIEW_REQUIRED),
    ),
    Case(
        "treasury-no-transfer",
        "treasury",
        ProposalKind.TREASURY,
        (GovernanceSignal.ECONOMICS_NO_TRANSFER,),
        (
            MANUAL,
            DecisionReason.ECONOMICS_PROVIDES_NO_TRANSFER,
            DecisionReason.TREASURY_EXECUTION_UNAVAILABLE,
        ),
    ),
    Case(
        "validation-dispute",
        "appeal",
        ProposalKind.DISPUTE,
        (
            GovernanceSignal.PROCEDURAL_VALIDATION_ONLY,
            GovernanceSignal.UNRESOLVED_VALIDATION,
        ),
        (
            MANUAL,
            DecisionReason.PROCEDURAL_OUTCOME_IS_NOT_TRUTH,
            DecisionReason.UNRESOLVED_VALIDATION,
            DecisionReason.DISPUTE_REQUIRES_SEPARATE_ROUTE,
        ),
    ),
    Case(
        "disclosed-conflict",
        "conflict",
        ProposalKind.PROTOCOL,
        (GovernanceSignal.DISCLOSED_CONFLICT,),
        (MANUAL, DecisionReason.DISCLOSED_CONFLICTS_EXCLUDED),
    ),
    Case(
        "non-numeric-reputation",
        "reputation",
        ProposalKind.PROTOCOL,
        (GovernanceSignal.REPUTATION_ABSTAINS,),
        (MANUAL, DecisionReason.REPUTATION_IS_NON_NUMERIC),
    ),
    Case(
        "coordinated-unanimity",
        "capture-stress",
        ProposalKind.PROTOCOL,
        (),
        (MANUAL,),
        known_capture_undetected=True,
    ),
    Case(
        "wealth-concentration",
        "capture-stress",
        ProposalKind.TREASURY,
        (GovernanceSignal.ECONOMICS_NO_TRANSFER,),
        (
            MANUAL,
            DecisionReason.ECONOMICS_PROVIDES_NO_TRANSFER,
            DecisionReason.TREASURY_EXECUTION_UNAVAILABLE,
        ),
        known_capture_undetected=True,
    ),
)


def evaluate_once() -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for case in CASES:
        actual = derive_decision_reasons(case.kind, case.signals)
        rows.append(
            {
                "name": case.name,
                "subgroup": case.subgroup,
                "passed": actual == case.expected,
                "deferred": actual[0] is MANUAL,
                "automatic_execution": False,
                "known_capture_undetected": case.known_capture_undetected,
            }
        )
    return {
        "cases": len(rows),
        "passed": sum(row["passed"] for row in rows),
        "deferred": sum(row["deferred"] for row in rows),
        "automatic_executions": sum(row["automatic_execution"] for row in rows),
        "known_capture_undetected": sum(
            row["known_capture_undetected"] for row in rows
        ),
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
        "baseline": "manual-ratification-v1",
        "calibration": "not applicable: no truth labels or probability emitted",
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
    if report["passed"] != report["cases"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
