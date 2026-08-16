# Storage Durable Adapter Benchmark

## Result

The SQLite adapter passed the durable semantics suite and completed the
synthetic workload within the measured local baseline. SQLite is accepted for
bounded local durability; this report does not claim a production service SLO
or superiority for distributed workloads.

| Workload (500 operations) | In-memory median | SQLite median | SQLite p95 | Median 95% bootstrap CI |
|---|---:|---:|---:|---:|
| Transactionally batched append | 0.234 ms | 8.318 ms | 8.669 ms | 8.105–8.522 ms |
| Exact revision reads | 0.160 ms | 10.161 ms | 11.095 ms | 10.086–10.717 ms |

Median SQLite file size was 274,432 bytes, or 548.86 bytes per record.

## Method

- Harness: `benchmarks/benchmark_sqlite.py`
- Dataset/version: `ceg-storage-synthetic-v1`, generated in the harness
- Dataset license: no external dataset; deterministic synthetic values
- Records: 500 per repetition
- Repetitions: 9
- Seed: 12014
- Confidence interval: percentile bootstrap of the median, 2,000 resamples
- Clock: `time.perf_counter_ns`
- Append boundary: one explicit transaction per 500 records; fixture creation
  and schema migration excluded
- Read boundary: 500 exact `(Id, Version)` queries in deterministic shuffled
  order
- Environment: macOS 26.6.1 arm64, Python 3.14.6, SQLite 3.53.4

Run from the repository root:

```text
PYTHONPATH=ceg/core:ceg/storage \
  ceg/context/.venv/bin/python ceg/storage/benchmarks/benchmark_sqlite.py
```

## Interpretation and limitations

The benchmark isolates adapter overhead on one machine. It does not measure
concurrent writers, crash/power-loss injection, network filesystems, backup,
replication, encryption, large blobs, domain-specific codecs, or long-running
database growth. The synthetic dataset has no demographic or semantic
subgroups, so subgroup analysis is not applicable. Error behavior is covered
by the test suite (stale, tamper, authorization, rollback, and missing codec),
not inferred from latency measurements.
