"""Reproducible structural benchmark for the API boundary contract."""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

MODULE = Path(__file__).parents[1]
CEG = MODULE.parent
for dependency in (CEG / "core", MODULE):
    sys.path.insert(0, str(dependency))

from core import (  # noqa: E402
    AdversarialInputError,
    Id,
    IdKind,
    MalformedInputError,
    ProvenanceRef,
    Version,
)

from api import (  # noqa: E402
    APIAction,
    APIErrorCode,
    AuthorizationError,
    Cursor,
    CursorCodec,
    Field,
    JSONObject,
    MutationKind,
    MutationRequest,
    Operation,
    OperationStatus,
    Precondition,
    Principal,
    ResourceRevision,
    SortDirection,
    authorize_mutation,
    error_from_exception,
    mutation_fingerprint,
    project_resource,
    resource_document,
    start_operation,
    transition_operation,
)

FIXTURE = MODULE / "benchmarks" / "fixtures" / "api_boundary_v1.json"
NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)
SECRET = b"benchmark-cursor-secret-has-at-least-thirty-two-bytes"


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


@dataclass(frozen=True)
class FixtureResource:
    id: Id
    version: Version
    provenance: ProvenanceRef
    timestamp: datetime


class Authority:
    def __init__(self, allowed: bool) -> None:
        self.allowed = allowed

    def allows(
        self,
        principal: Principal,
        action: APIAction,
        resource: Id | None,
    ) -> bool:
        del principal, action, resource
        return self.allowed


def _load() -> dict[str, Any]:
    value: object = json.loads(FIXTURE.read_text())
    if not isinstance(value, dict):
        raise ValueError("API benchmark fixture must be a JSON object")
    return cast(dict[str, Any], value)


@dataclass(frozen=True)
class PreparedValues:
    resource: FixtureResource
    revision: ResourceRevision
    principal: Principal
    mutation: MutationRequest
    cursor: Cursor
    codec: CursorCodec
    token: str
    operation: Operation


def _prepared() -> tuple[dict[str, Any], PreparedValues]:
    corpus = _load()
    resource = FixtureResource(
        Id(IdKind.CLAIM, "benchmark-claim"),
        Version(5),
        provenance("benchmark-claim-source"),
        NOW,
    )
    revision = ResourceRevision(resource.id, resource.version, resource.provenance)
    principal = Principal("benchmark-client", ("claims:write",))
    mutation = MutationRequest(
        schema_version=V1,
        kind=MutationKind.UPDATE,
        resource=resource.id,
        principal=principal,
        idempotency_key="benchmark-operation",
        precondition=Precondition(False, resource.version),
        fields=JSONObject((Field("proposition", "A scoped claim"),)),
        provenance=resource.provenance,
    )
    cursor = Cursor(
        schema_version=V1,
        collection="claims",
        sort_key="updated_at,id",
        direction=SortDirection.ASCENDING,
        last=revision,
    )
    codec = CursorCodec(SECRET, supported_schema_versions=(V1,))
    token = codec.encode(cursor)
    operation = start_operation(
        id=Id(IdKind.ACTIVITY, "benchmark-operation"),
        version=V1,
        schema_version=V1,
        provenance=provenance("benchmark-operation-start"),
        timestamp=NOW,
        target=revision,
        principal=principal,
        method="ceg.api.operation-v1",
        method_version=V1,
        authority=Authority(True),
    )
    return corpus, PreparedValues(
        resource=resource,
        revision=revision,
        principal=principal,
        mutation=mutation,
        cursor=cursor,
        codec=codec,
        token=token,
        operation=operation,
    )


def _evaluate_once(
    prepared: tuple[dict[str, Any], PreparedValues],
) -> tuple[dict[str, Any], dict[str, bool], dict[str, float]]:
    corpus, values = prepared
    resource = values.resource
    mutation = values.mutation
    cursor = values.cursor
    codec = values.codec
    token = values.token
    operation = values.operation
    principal = values.principal

    dto = project_resource(
        resource,
        schema_version=V1,
        fields=JSONObject((Field("state", "unknown"),)),
        uncertainty="not resolved",
    )
    document = resource_document(dto)
    checks: dict[str, bool] = {
        "resource-preservation": (
            dto.id == resource.id
            and dto.version == resource.version
            and document["uncertainty"] == "not resolved"
        ),
        "cursor-roundtrip": codec.decode(token) == cursor,
        "mutation-precondition": (
            mutation.precondition.expected_version == resource.version
            and len(mutation_fingerprint(mutation)) == 64
        ),
    }
    payload, signature = token.split(".")
    replacement = "A" if signature[0] != "A" else "B"
    try:
        codec.decode(f"{payload}.{replacement}{signature[1:]}")
        checks["cursor-tamper"] = False
    except AdversarialInputError:
        checks["cursor-tamper"] = True
    try:
        authorize_mutation(mutation, Authority(False))
        checks["authorization-denial"] = False
    except AuthorizationError:
        checks["authorization-denial"] = True
    abstained = transition_operation(
        operation,
        OperationStatus.ABSTAINED,
        version=Version(2),
        provenance=provenance("benchmark-operation-abstained"),
        timestamp=NOW,
        actor=principal,
        authority=Authority(True),
        uncertainty="application result remains unknown",
    )
    checks["operation-abstention"] = (
        abstained.status is OperationStatus.ABSTAINED and abstained.result is None
    )
    error = error_from_exception(
        MalformedInputError("secret hostile input"),
        schema_version=V1,
        trace_id="benchmark-trace",
    )
    checks["error-redaction"] = (
        error.code is APIErrorCode.MALFORMED_INPUT
        and "secret hostile input" not in error.message
    )
    subgroups = {
        row["subgroup"]: float(checks[row["id"]]) for row in corpus["scenarios"]
    }
    return corpus, checks, subgroups


def _bootstrap_interval(
    values: list[float],
    *,
    samples: int,
    seed: int,
) -> tuple[float, float]:
    rng = random.Random(seed)
    medians = sorted(
        statistics.median(rng.choices(values, k=len(values))) for _ in range(samples)
    )
    return (
        medians[int(0.025 * (samples - 1))],
        medians[int(0.975 * (samples - 1))],
    )


def run(*, cases: int, repetitions: int, bootstrap_samples: int) -> dict[str, object]:
    prepared = _prepared()
    corpus, checks, subgroup_accuracy = _evaluate_once(prepared)
    timings: list[float] = []
    tracemalloc.start()
    for _ in range(repetitions):
        start = time.perf_counter()
        for _ in range(cases):
            _evaluate_once(prepared)
        timings.append((time.perf_counter() - start) * 1_000)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    median_ms = statistics.median(timings)
    low, high = _bootstrap_interval(
        timings,
        samples=bootstrap_samples,
        seed=corpus["seed"],
    )
    checks_per_repetition = cases * len(checks)
    return {
        "dataset": corpus["dataset"],
        "version": corpus["version"],
        "license": corpus["license"],
        "seed": corpus["seed"],
        "contract_passed": sum(checks.values()),
        "contract_total": len(checks),
        "checks": checks,
        "subgroup_accuracy": subgroup_accuracy,
        "semantic_accuracy": "not applicable: structural API boundary only",
        "cases_per_repetition": checks_per_repetition,
        "repetitions": repetitions,
        "median_ms": median_ms,
        "median_95_interval_ms": (low, high),
        "throughput_checks_per_second": checks_per_repetition / (median_ms / 1_000),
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
