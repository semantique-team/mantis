---
name: problem-scoping-and-budget
description: Use when starting a new local or edge AI model project, before writing data pipelines or training code, to lock the deployment contract, single normalizer, resource ceilings, and kernel compatibility.
---

Define the hard deployment contract and verify hardware viability before writing training code.

## When to use

- Kickoff of any new small/local model project or major architecture pivot.
- Before choosing a pretrained backbone, tokenizer, quantization scheme, or target runtime.
- Not for tuning an already-scoped model whose contract is frozen (amend `scoping-brief.md` explicitly instead).

## Workflow

1. Copy [templates/scoping-brief.md](templates/scoping-brief.md) to `docs/scoping-brief.md` in the target repo.
2. State the task, exact input/output contract, and explicit non-goals (e.g. non-streaming, no punctuation, variable candidate count).
3. Define **one canonical normalizer** (text, audio, or feature preprocessing rule) shared across training, tokenizer/vocab building, evaluation, and runtime. Record its path and version.
4. Set numeric ceilings before picking an architecture:
   - Total **required runtime asset bytes** (model weights, LM/index, VAD, vocab, config, `NOTICE`). Exclude external browser/Python runtimes only if stated explicitly.
   - Peak training RAM/VRAM and inference residency.
   - Target latency or real-time factor (RTFx) on the real target device (CPU, WASM 1-thread vs 4-thread, MLX, CoreML, CUDA, DirectML).
5. Lock the **packaging contract** (exact file list and SHA-256 verification rule loaded by the runtime).
6. Run the **kernel and runtime compatibility check** using [references/runtime-and-kernel-checks.md](references/runtime-and-kernel-checks.md):
   - Confirm whether every layer/op in the candidate backbone has fused kernels on the local device (macOS MPS/MLX, Windows CUDA/DirectML, or WSL2).
   - If the architecture relies on CUDA/Triton-only kernels (e.g. `flash-linear-attention`, `causal-conv1d`) unavailable on the host — or native Win32 Python lacks working wheels and WSL2 is not used — route training to `colab-agent-training` immediately rather than wasting time on slow local fallbacks.
7. Choose primary, guardrail, and diagnostic metrics plus the target compute host (`local-training-apple-silicon` for Apple Silicon or Windows/local hosts, vs `colab-agent-training`).

## Stop rules

- Stop if no candidate architecture can satisfy the byte/RAM ceiling even after realistic quantization estimates (`fp16`/`int8` plus auxiliary files like LM/VAD).
- Stop if two different normalizers exist in the repo; unify them before generating manifests or shards.
- Stop if the deployment contract lacks a target runtime or hard ceiling; do not train "to see how big it gets".

## Handoff

- **Requires:** problem statement, target deployment host, and hardware constraints.
- **Produces:** `docs/scoping-brief.md` (with kernel/runtime viability verdict and chosen training host).
- **Next:** `dataset-hygiene-and-leakage` (Stage 1).
- **On failure:** pivot backbone/architecture, adjust the ceiling with stakeholder sign-off, or route training to `colab-agent-training`.
