# Economics No-Transfer Control Benchmark

## Result

The v1 baseline passed **8/8** structural cases and emitted **8/8** explicit
abstentions, **zero reward amounts**, and **zero assets**. Procedural support,
rejection, disagreement, upstream abstention, unanimous confidence, coordinated
unanimity, and Sybil unanimity never became truth or payment.

The control does not detect the coordinated-unanimity or Sybil-unanimity cases.
Both are reported as known undetected attacks. Because the mechanism transfers
nothing, they cannot extract value through this boundary, but detection and
identity continuity remain external requirements for any future mechanism.

## Dataset and method

- Dataset: `ceg-economics-no-transfer-control` version 1.0.0
- License: CC0-1.0; synthetic structural records, no personal data
- Annotation provenance: `docs/ECONOMICS.md`, `docs/KNOWLEDGEFI.md`,
  `docs/TOKENOMICS.md`, `docs/SECURITY.md`, ADR 0022, and ADR 0026
- Split: exhaustive curated contract cases; no fitting or train/test split
- Subgroups: procedural, unresolved, sparse-reputation, confidence-stress,
  collusion-stress, and Sybil-stress
- Baseline: deterministic reason classification for the versioned no-transfer
  control
- Metrics: contract conformance, abstention count, amount emission count, known
  undetected attack count, subgroup conformance, runtime, throughput, and peak
  traced memory
- Seed: 26001

On the local verification environment, 500 iterations of eight checks over nine
repetitions took a median **21.013 ms per 4,000 checks** (seeded bootstrap 95%
median interval **20.674–21.341 ms**), or approximately **190,362 checks/s**,
with **4,960 peak traced bytes**.

The interval measures local runtime variability only. The structural corpus is
not representative behavioral or economic evidence.

## Calibration and error analysis

Calibration, utility, welfare, budget balance, participation response, and
distributional impact are **not applicable**: the corpus deliberately provides
no independently resolved social-value labels and the baseline emits no numeric
reward. Any accuracy or calibration statistic over economic value would invent
missing semantics.

Unanimous confidence and procedure remain non-economic inputs. Contested and
abstaining outcomes add an explicit unresolved-validation reason. An abstaining
reputation estimate remains visible and adds an explicit reason; it is never
converted into a scalar weight. Coordinated and Sybil panels look procedurally
supported because the supplied records contain no independently established
attack linkage.

The fixture does not model real participant behavior, identity continuity,
adaptive cartels, bribery, reciprocal rewards, delayed resolution, risk
preferences, legal constraints, appeals at scale, privacy leakage, unequal
access, or any non-zero mechanism.

## Reproduction

From `ceg/economics`:

```text
PYTHONDONTWRITEBYTECODE=1 \
../context/.venv/bin/python benchmarks/benchmark_economics.py
```

Use `--smoke` for the bounded CI check.
