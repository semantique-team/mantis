---
language:
  - <en>
license: apache-2.0
tags:
  - <task>
  - local-ai
---

# <Model Name> (<version>)

> <One-sentence plain description of what the model does, its package size, and target runtime. No hype.>

## Summary

| Field | Value |
| --- | --- |
| Version | `<vX.Y.Z>` |
| Architecture / Params | `<backbone + head, trainable / total params>` |
| Package size | `<bytes / MB>` (ceiling: `<ceiling>`) |
| Runtime | `<CPU / ONNX WASM / MLX / CoreML>` |
| License | `<Apache-2.0>` (see `NOTICE` for third-party attributions) |
| Source code | `<repo URL>` |

## Evaluation (Shipped Runtime Artifact)

State the exact artifact format (e.g. `INT8 ONNX`, `fp16`), normalizer, decoder/temperature settings, and split roles. Label reused splits and unmatched baselines explicitly.

| Set | Role | n | Primary metric | Secondary / ECE | Notes |
| --- | --- | --- | --- | --- | --- |
| `<dev>` | `dev/ranking` | `<n>` | `<val>` | `<val>` | |
| `<test>` | `reused` / `external` | `<n>` | `<val>` | `<val>` | <e.g. 95% CI, 1 speaker> |

### Unmatched Reference Baselines (Context Only)

*Different pretraining data, parameter count (e.g. Nx larger), and compute — not a leaderboard.*

| System | Artifact size | `<Set 1>` | `<Set 2>` |
| --- | --- | --- | --- |
| `<model>` | `<size>` | `<val>` | `<val>` |

## Calibration & Quantization Parity

- **Calibration (if applicable):** `<val-fitted T, test ECE vs OOD ECE, escalation threshold>`
- **Quantization gate:** `<fp32/fp16 ref vs int8 delta, ECE delta, argmax flips, artifact path>`
- **Target runtime parity:** `<Python vs browser/WASM/MLX delta, threads, COOP/COEP status, visibility>`

## Training & Data Provenance

- **Data sources & licenses:** `<list with URLs, revisions, hours/rows, oversampling; note zero CC-BY-NC in training>`
- **Leakage audit:** `<tool report path, exact matches = 0, n-gram share>`
- **Hardware & recipe:** `<host, precision, steps/epochs, wall time, peak RAM, seeds>`

## Negative Results & Closed Lines

- `<E-xxx: what failed and why it was rejected>`

## Honest Limits

1. **Domain / data boundary:** <specific gap>
2. **External generalization:** <speaker/entity count>
3. **Weak slices:** <exact failing categories/languages>
4. **Formatting & runtime limits:** <casing, max length, non-streaming, noise/OOD modes>
5. **Seed coverage:** <single seed vs N seeds spread>

## Package Contents (`SHA-256`)

| File | Bytes | SHA-256 |
| --- | --- | --- |
| `<model>` | `<bytes>` | `<sha256>` |
| `config.json` | `<bytes>` | `<sha256>` |
| `NOTICE` | `<bytes>` | `<sha256>` |

## Citation

See `CITATION.cff` (and preprint link once assigned).
