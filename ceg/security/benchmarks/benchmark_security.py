"""Reproducible structural benchmark for the security baseline contract."""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, cast

MODULE = Path(__file__).parents[1]
CEG = MODULE.parent
for dependency in (CEG / "core", MODULE):
    sys.path.insert(0, str(dependency))

from core import AdversarialInputError, Id, IdKind, ProvenanceRef, Version  # noqa: E402

from security import (  # noqa: E402
    AuthorizationError,
    Control,
    ControlKind,
    ControlState,
    Finding,
    FindingOutcome,
    InMemorySecurityRepository,
    InventoryCoverage,
    RevisionRef,
    SecurityAction,
    SecurityActivity,
    Severity,
    Threat,
    ThreatClass,
    assess_controls,
)
from security.auth import authorize  # noqa: E402

FIXTURE = MODULE / "benchmarks" / "fixtures" / "security_controls_v1.json"
NOW = datetime(2026, 8, 31, tzinfo=timezone.utc)
V1 = Version(1)
V2 = Version(2)


def provenance(value: str) -> ProvenanceRef:
    return ProvenanceRef(Id(IdKind.PROVENANCE, value))


def ref(value: str, kind: IdKind = IdKind.ENTITY) -> RevisionRef:
    return RevisionRef(Id(kind, value), V1, provenance(f"{value}:source"))


class Authority:
    def allows(
        self,
        actor: RevisionRef,
        action: SecurityAction,
        subject: Id,
    ) -> bool:
        del actor, action, subject
        return False


@dataclass(frozen=True)
class Prepared:
    threat: Threat
    activity: SecurityActivity
    declared: Control
    evidenced: Control


def _load() -> dict[str, Any]:
    value: object = json.loads(FIXTURE.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("security benchmark fixture must be a JSON object")
    return cast(dict[str, Any], value)


def _prepared() -> tuple[dict[str, Any], Prepared]:
    actor = ref("agent:benchmark-reviewer", IdKind.AGENT)
    activity = SecurityActivity(
        id=Id(IdKind.ACTIVITY, "security:activity:benchmark-v1"),
        version=V1,
        provenance=provenance("benchmark:activity:source"),
        timestamp=NOW,
        method="structural-control-inventory",
        method_version=V1,
        actor=actor,
    )
    threat = Threat(
        id=Id(IdKind.ENTITY, "security:threat:benchmark-injection"),
        version=V1,
        provenance=provenance("benchmark:threat:source"),
        timestamp=NOW,
        threat_class=ThreatClass.AI,
        title="Untrusted instructions enter a proposal boundary",
        asset=ref("ai:proposal:benchmark", IdKind.RESULT),
        trust_boundary="Retrieved artifact to proposal generator",
        attacker="Synthetic artifact author",
        attack="Embed an instruction in content",
        impact="The proposal may include an unsupported action",
        severity=Severity.HIGH,
        residual_risk="Novel encodings remain possible",
    )
    threat_ref = RevisionRef(threat.id, threat.version, threat.provenance)

    def control(
        suffix: str,
        state: ControlState,
        evidence: tuple[RevisionRef, ...] = (),
    ) -> Control:
        return Control(
            id=Id(IdKind.ENTITY, f"security:control:{suffix}"),
            version=V1,
            provenance=provenance(f"benchmark:control:{suffix}:source"),
            timestamp=NOW,
            title="Isolate untrusted content",
            kind=ControlKind.PREVENT,
            state=state,
            owner=ref("agent:benchmark-owner", IdKind.AGENT),
            threats=(threat_ref,),
            description="Preserve content as data with an exact source revision.",
            evidence=evidence,
        )

    return _load(), Prepared(
        threat,
        activity,
        control("declared", ControlState.IMPLEMENTED),
        control(
            "evidenced",
            ControlState.VERIFIED,
            (ref("evidence:benchmark:verification", IdKind.EVIDENCE),),
        ),
    )


def _finding(
    values: Prepared, controls: tuple[Control, ...], coverage: InventoryCoverage
) -> Finding:
    return assess_controls(
        values.threat,
        controls,
        values.activity,
        coverage,
        provenance=provenance("benchmark:finding:source"),
        timestamp=NOW,
    )


def _evaluate_once(
    prepared: tuple[dict[str, Any], Prepared],
) -> tuple[dict[str, Any], dict[str, bool]]:
    corpus, values = prepared
    evidenced = _finding(values, (values.evidenced,), InventoryCoverage.COMPLETE)
    declared = _finding(values, (values.declared,), InventoryCoverage.COMPLETE)
    gap = _finding(values, (), InventoryCoverage.COMPLETE)
    unknown = _finding(values, (), InventoryCoverage.INCOMPLETE)
    later = replace(values.threat, version=V2)
    pinned = assess_controls(
        later,
        (values.declared,),
        values.activity,
        InventoryCoverage.COMPLETE,
        provenance=provenance("benchmark:pinned-finding:source"),
        timestamp=NOW,
    )
    checks = {
        "evidence-presence": (
            evidenced.outcome is FindingOutcome.CONTROL_EVIDENCED
            and evidenced.uncertainty is not None
        ),
        "declared-not-evidenced": (declared.outcome is FindingOutcome.CONTROL_DECLARED),
        "complete-gap": gap.outcome is FindingOutcome.GAP,
        "incomplete-unknown": (
            unknown.outcome is FindingOutcome.UNKNOWN
            and unknown.uncertainty is not None
        ),
        "exact-revision": pinned.outcome is FindingOutcome.GAP,
    }
    try:
        authorize(
            Authority(),
            values.activity.actor,
            SecurityAction.ACCEPT_RISK,
            values.threat.id,
        )
        checks["authorization-denial"] = False
    except AuthorizationError:
        checks["authorization-denial"] = True
    repository = InMemorySecurityRepository()
    repository.append(values.threat)
    try:
        repository.append(replace(values.threat, title="Tampered replay"))
        checks["tampered-replay"] = False
    except AdversarialInputError:
        checks["tampered-replay"] = True
    return corpus, checks


def _wilson(successes: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    rate = successes / total
    denominator = 1 + z * z / total
    center = (rate + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total**2))
    margin /= denominator
    return center - margin, center + margin


def run(iterations: int) -> dict[str, Any]:
    prepared = _prepared()
    random.seed(cast(int, prepared[0]["seed"]))
    durations: list[float] = []
    successes = 0
    total = 0
    latest: dict[str, bool] = {}
    tracemalloc.start()
    for _ in range(iterations):
        started = time.perf_counter()
        _, latest = _evaluate_once(prepared)
        durations.append((time.perf_counter() - started) * 1_000)
        successes += sum(latest.values())
        total += len(latest)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    lower, upper = _wilson(successes, total)
    scenarios = cast(list[dict[str, str]], prepared[0]["scenarios"])
    subgroup = {
        name: all(latest[item["id"]] for item in scenarios if item["subgroup"] == name)
        for name in sorted({item["subgroup"] for item in scenarios})
    }
    return {
        "dataset": prepared[0]["dataset"],
        "version": prepared[0]["version"],
        "license": prepared[0]["license"],
        "seed": prepared[0]["seed"],
        "iterations": iterations,
        "checks": latest,
        "subgroups": subgroup,
        "contract_pass_rate": successes / total,
        "wilson_95_ci": [lower, upper],
        "latency_ms_p50": statistics.median(durations),
        "latency_ms_p95": sorted(durations)[max(0, math.ceil(0.95 * iterations) - 1)],
        "peak_bytes": peak,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    result = run(20 if args.smoke else 1_000)
    print(json.dumps(result, indent=2, sort_keys=True))
    if not all(cast(dict[str, bool], result["checks"]).values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
