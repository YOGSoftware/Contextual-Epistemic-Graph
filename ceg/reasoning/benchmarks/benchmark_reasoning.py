"""Reproducible synthetic benchmark for the bounded reasoning baselines.

Dataset: deterministic general logical/probabilistic/argument graph fixtures
created below; no external dataset or license applies. The cases measure
contract behavior, not scientific truth or population performance.
"""

from __future__ import annotations

import json
import platform
import random
import statistics
import time
import tracemalloc
from collections.abc import Callable

from core import Id, IdKind, Version

from argumentation import Attack, grounded_extension
from conftest import (
    NOW,
    argument,
    argument_activity,
    belief,
    claim,
    context,
    dependence,
    evidence,
    likelihood,
    logic_profile,
    probability_activity,
    provenance,
    semantics_profile,
    symbolic_activity,
    theory,
)
from probabilistic import update_belief
from reasoning import (
    MethodKind,
    ReasoningActivity,
    ReasoningRequest,
    compose,
    record_method_result,
)
from symbolic import EntailmentStatus, Literal, Rule, infer

SEED = 16_001
CASES = 500
REPETITIONS = 9
BOOTSTRAP_SAMPLES = 2_000


def timed(operation: Callable[[], object]) -> float:
    started = time.perf_counter_ns()
    operation()
    return (time.perf_counter_ns() - started) / 1_000_000


def summarize(samples: list[float], rng: random.Random) -> dict[str, float]:
    ordered = sorted(samples)
    bootstrapped = sorted(
        statistics.median(rng.choices(samples, k=len(samples)))
        for _ in range(BOOTSTRAP_SAMPLES)
    )
    median = statistics.median(samples)
    return {
        "median_ms": round(median, 3),
        "p95_ms": round(ordered[-1], 3),
        "median_95ci_low_ms": round(bootstrapped[int(0.025 * BOOTSTRAP_SAMPLES)], 3),
        "median_95ci_high_ms": round(bootstrapped[int(0.975 * BOOTSTRAP_SAMPLES)], 3),
        "throughput_per_second": round(CASES / (median / 1_000), 1),
    }


def peak_bytes(operation: Callable[[], object]) -> int:
    tracemalloc.start()
    operation()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def fixtures():
    target = Literal("target")
    symbolic_cases = (
        (theory(facts=(target,)), EntailmentStatus.ENTAILED),
        (theory(facts=(target.complement(),)), EntailmentStatus.CONTRADICTED),
        (theory(facts=(target, target.complement())), EntailmentStatus.BOTH),
        (
            theory(
                facts=(Literal("premise"),),
                rules=(Rule("irrelevant", (Literal("premise"),), Literal("other")),),
            ),
            EntailmentStatus.UNKNOWN,
        ),
    )
    evidence_item = evidence("benchmark")
    dependence_result = dependence((evidence_item,))
    likelihood_value = likelihood(evidence_item)
    scope = context()
    a, b, c = (
        argument("benchmark-a", scope=scope),
        argument("benchmark-b", scope=scope),
        argument("benchmark-c", scope=scope),
    )

    def attack(value, source, target_argument):
        return Attack(
            id=Id(IdKind.EDGE, value),
            version=Version(1),
            provenance=provenance(value),
            timestamp=NOW,
            attacker=(source.id, source.version),
            target=(target_argument.id, target_argument.version),
        )

    attacks = (attack("benchmark-a-b", a, b), attack("benchmark-b-c", b, c))
    symbolic_result = infer(symbolic_cases[0][0], logic_profile(), symbolic_activity())
    probability_result = update_belief(
        belief(scope),
        (likelihood_value,),
        dependence_result,
        probability_activity(),
    )
    argument_result = grounded_extension(
        claim(),
        Version(4),
        scope,
        (a, b, c),
        attacks,
        (),
        semantics_profile(),
        argument_activity(),
    )
    request = ReasoningRequest(
        id=Id(IdKind.QUERY, "benchmark-request"),
        version=Version(1),
        provenance=provenance("benchmark-request"),
        timestamp=NOW,
        target=claim(),
        target_version=Version(4),
        context=scope,
        methods=(
            MethodKind.SYMBOLIC,
            MethodKind.PROBABILISTIC,
            MethodKind.ARGUMENTATION,
        ),
    )
    coordination_activity = ReasoningActivity(
        id=Id(IdKind.ACTIVITY, "benchmark-compose"),
        version=Version(1),
        provenance=provenance("benchmark-compose"),
        timestamp=NOW,
        method="ceg.reasoning.lossless-compose-v1",
    )
    method_results = tuple(
        record_method_result(item)
        for item in (symbolic_result, probability_result, argument_result)
    )
    return (
        symbolic_cases,
        (belief(), likelihood_value, dependence_result),
        (scope, (a, b, c), attacks),
        (request, method_results, coordination_activity),
    )


def main() -> None:
    symbolic_cases, probability_case, argument_case, coordination_case = fixtures()

    def baseline() -> int:
        return sum(index & 1 for index in range(CASES))

    def symbolic_workload() -> int:
        correct = 0
        for index in range(CASES):
            case, expected = symbolic_cases[index % len(symbolic_cases)]
            correct += (
                infer(case, logic_profile(), symbolic_activity()).status is expected
            )
        return correct

    def probability_workload() -> int:
        belief_value, likelihood_value, dependence_result = probability_case
        correct = 0
        for _ in range(CASES):
            result = update_belief(
                belief_value,
                (likelihood_value,),
                dependence_result,
                probability_activity(),
            )
            correct += abs(result.posterior.probability("true") - 0.8) < 1e-12
        return correct

    def argument_workload() -> int:
        scope, arguments, attacks = argument_case
        correct = 0
        expected = (arguments[0].id, arguments[2].id)
        for _ in range(CASES):
            result = grounded_extension(
                claim(),
                Version(4),
                scope,
                arguments,
                attacks,
                (),
                semantics_profile(),
                argument_activity(),
            )
            correct += tuple(item[0] for item in result.accepted) == expected
        return correct

    def coordination_workload() -> int:
        request, method_results, activity = coordination_case
        return sum(
            len(compose(request, method_results, activity).results) == 3
            for _ in range(CASES)
        )

    workloads = {
        "baseline_loop": baseline,
        "symbolic_horn": symbolic_workload,
        "probabilistic_update": probability_workload,
        "argumentation_grounded": argument_workload,
        "coordination_compose": coordination_workload,
    }
    accuracy = {
        name: operation() / CASES
        for name, operation in workloads.items()
        if name != "baseline_loop"
    }
    samples = {
        name: [timed(operation) for _ in range(REPETITIONS)]
        for name, operation in workloads.items()
    }
    rng = random.Random(SEED)
    report = {
        "benchmark": "ceg-reasoning-synthetic-v1",
        "dataset": "deterministic synthetic fixtures; no external dataset/license",
        "seed": SEED,
        "cases_per_repetition": CASES,
        "repetitions": REPETITIONS,
        "bootstrap_samples": BOOTSTRAP_SAMPLES,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "results": {name: summarize(values, rng) for name, values in samples.items()},
        "expected_case_accuracy": accuracy,
        "resource_cost": {
            name: {"peak_tracemalloc_bytes": peak_bytes(operation)}
            for name, operation in workloads.items()
        },
        "subgroups": {
            "symbolic_statuses": [item.value for item in EntailmentStatus],
            "social_or_demographic_subgroups": "not applicable to synthetic structural fixtures",
        },
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
