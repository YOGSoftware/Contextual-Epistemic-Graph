# API Boundary Benchmark

## Result

The v1 baseline passed **7/7** structural contract cases covering exact
resource projection, authenticated cursor round-trip and tamper rejection,
mutation preconditions, authorization denial, explicit operation abstention,
and stable error redaction.

This result validates boundary behavior only. It does not measure semantic
accuracy, authorization-policy quality, transport latency, service throughput,
storage durability, or protection against every attack.

## Dataset and method

- Dataset: `ceg-api-boundary` version 1.0.0
- License: CC0-1.0; synthetic structural records, no personal data
- Annotation provenance: `docs/API.md`, `docs/SECURITY.md`, and ADR 0024
- Split: exhaustive curated contract cases; no fitting or train/test split
- Subgroups: projection, pagination, adversarial, mutation, authorization,
  operation, and error
- Baseline: exact version/provenance projection, HMAC-authenticated cursor,
  explicit write precondition and idempotency key, injected authorization,
  deterministic operation transition, and redacted typed error mapping
- Metrics: contract and subgroup conformance, runtime, throughput, and peak
  traced memory
- Seed: 24001

On Darwin / Python 3.14.6, 500 iterations of seven checks over nine
repetitions took a median **145.910 ms per 3,500 checks** (95% bootstrap
interval **144.405–147.004 ms**), or approximately **23,987.3 checks/s**, with
**14,247 peak traced bytes**.

The interval measures local in-process runtime variability only. It is not a
network-service latency or capacity objective.

## Calibration and error analysis

Calibration is **not applicable**: the fixture contains no truth labels and
the module emits no probability or universal confidence. Treating structural
contract conformance as semantic accuracy would be an epistemic error.

All seven subgroups achieved 1.0 conformance in this small corpus. Cursor
tampering raises a typed adversarial failure, authorization denial raises a
typed boundary failure, unresolved asynchronous work is represented by
`ABSTAINED`, and raw internal exception text is not returned. The corpus does
not measure key rotation, cursor expiry, distributed replay, policy
misconfiguration, side channels, transport encodings, storage races, denial
of service at scale, multilingual text, or application-service correctness.

## Reproduction

From `ceg/api`:

```text
PYTHONDONTWRITEBYTECODE=1 \
../context/.venv/bin/python benchmarks/benchmark_api.py
```

Use `--smoke` for the bounded repository gate.
