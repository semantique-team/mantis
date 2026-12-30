# Scoping Brief — <Project / Model Name>

- **Date:** <YYYY-MM-DD>
- **Owner:** <name/team>
- **Status:** draft | frozen
- **Repo / Version target:** <repo> / <vX.Y.Z>

## 1. Task and I/O Contract

- **Task:** <one sentence describing the decision/prediction/generation task>
- **Inputs:** <modality, sample rate / max length / schema>
- **Outputs:** <format, casing/punctuation rules, confidence/escalation verdict>
- **Explicit non-goals:** <e.g. non-streaming, no user glossary, max 30 s input>

## 2. Single Normalizer Invariant

- **Canonical module/script:** `<path/to/normalize>`
- **Rules summary:** <lowercasing, punctuation, numbers, whitespace, audio RMS/SR>
- **Shared across:** train / tokenizer / eval / runtime (yes/no — must be yes)

## 3. Metrics

- **Primary metric(s):** <name, direction, definition>
- **Guardrail / veto metric(s):** <e.g. rare-term ETA, ECE, silence hallucination rate>
- **External / OOD diagnostic set(s):** <set names, license, read-only status>

## 4. Resource and Deployment Ceilings

| Constraint | Ceiling | Notes |
| --- | --- | --- |
| Total required runtime package | `<bytes / MB>` | Include weights + aux models + LM + vocab + config + `NOTICE` |
| Inference peak RAM / VRAM | `<MB / GB>` | On target device |
| Latency / RTFx target | `<ms or Nx>` | State cold vs warm, threads, and COOP/COEP status |
| Training host & budget | `local | colab` | Max wall time / GPU tier (e.g. T4/L4/A100, M5 Pro 16 GB, Windows RTX / WSL2) |

## 5. Runtime and Kernel Compatibility Verdict

- **Candidate backbone / layers:** <architecture and custom ops>
- **Local fused kernels verified?** yes / no (evidence: <10–20 step probe or docs>; note native Win32 vs WSL2 if on Windows)
- **Target serving runtime(s):** <ONNX/WASM, DirectML, CUDA, MLX, CoreML, CPU, FastAPI>
- **Chosen training skill:** `local-training-apple-silicon` | `colab-agent-training`

## 6. Packaging Contract (Required Files)

| File | Purpose | Max expected size |
| --- | --- | --- |
| `<model.int8.onnx>` | Model weights | `<bytes>` |
| `<config.json>` | Runtime config + SHA-256 hashes | `<bytes>` |
| `NOTICE` | Third-party attributions | `<bytes>` |

## 7. Open Risks

- <specific risk + how Stage 1–5 will test it>
