---
name: local-training-apple-silicon
description: Use when training or fine-tuning a small model locally on Apple Silicon (e.g. M3/M5 Pro 16 GB) or any memory-constrained local host, including memory probes, activation checkpointing, atomic resumable saves, and collapse canaries.
---

Run stable, crash-safe, memory-probed training on constrained local hardware without silent failures.

## When to use

- Stage 3a when `scoping-brief.md` confirms local fused kernels work and fits within host memory.
- Profiles Apple Silicon (M3/M5 Pro 16 GB unified memory) as primary reference; principles apply to any constrained GPU/laptop.
- Route to `colab-agent-training` instead if kernels are CUDA/Triton-only or the memory probe fails.

## Workflow

1. Confirm `docs/scoping-brief.md`, `leakage_audit.json`, and frozen `protocol.md` exist before starting.
2. Run a **real-data 200-step memory and throughput probe** (worst-case batch bucket, real loader, no fake tiny tensor) with and without per-block activation checkpointing — see [references/apple-silicon-and-profiles.md](references/apple-silicon-and-profiles.md). Record peak memory, median `s/step`, and non-finite loss count.
3. Configure safe local defaults:
   - Enable per-block activation checkpointing whenever it gives comfortable headroom (e.g. ≤ 12.5 GB on a 16 GB Mac).
   - Use `bf16` (verify numerical stability in probe) and keep EMA / LR schedules explicit.
   - On macOS, run on AC power under `caffeinate -i` for multi-hour jobs.
   - Avoid unnecessary device-side scalar conversions inside hot loops (prevents sync bottlenecks and GPU deadlocks).
4. Save **resumable atomic checkpoints** every ~20 minutes (or N steps) using [scripts/atomic_io.py](scripts/atomic_io.py):
   - Persist `model + optimizer + scheduler + RNG state + step` (never weights alone).
   - Write via `atomic_write_bytes` / `atomic_write_json` and emit a SHA-256 manifest via `write_checkpoint_manifest`.
   - Verify integrity before resuming: `python3 scripts/atomic_io.py verify-manifest <ckpts>/manifest.json`.
5. Run live safety checks every eval interval:
   - Abort immediately on any NaN/Inf loss or gradient norm.
   - Run an **early collapse canary** (fixed silence clips, neutral inputs, or class-distribution check) to catch constant-output collapse (e.g. emitting `"x"` on every silence clip) early.
6. Log exact config, git HEAD + dirty flag, dataset hashes, runtime duration, peak memory, and seed into `runs/<id>/`. Keep checkpoints/shards out of git.
7. Run a second seed (or 4-seed diagnostic) whenever a gap is small or a collapse appears — never generalize from one seed.

## Stop rules

- Stop and switch to `colab-agent-training` if kernels fall back to slow pure-PyTorch reference ops or peak memory exceeds safe headroom even with checkpointing and reduced batch size.
- Stop on any non-finite loss, corrupted manifest (`verify-manifest` exit `2`), or persistent collapse canary across checkpoints.
- Stop if AC power/thermal throttling stalls throughput far below the probe baseline.

## Handoff

- **Requires:** `docs/scoping-brief.md` (`training_host: local`), `leakage_audit.json`, and frozen `protocol.md`.
- **Produces:** verified resumable checkpoints + SHA-256 manifest, probe JSON, training logs, and `runs/<id>/` config.
- **Next:** `calibration-and-evaluation` (Stage 4).
- **On failure:** resume from last hash-verified checkpoint, run multi-seed diagnosis on collapse, or switch to `colab-agent-training` (Stage 3b).
