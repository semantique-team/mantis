---
name: colab-agent-training
description: Use when offloading model training or GPU evaluation to Google Colab directly from a coding agent via google-colab-cli or colab-mcp (or manual Colab/Kaggle fallback), with clean snapshot manifests, resumable checkpoints, and verified teardown.
---

Drive Google Colab GPUs cleanly from a coding agent without stale uploads, leaked secrets, lost checkpoints, or lingering runtimes.

## When to use

- Stage 3b when `scoping-brief.md` selects remote training (CUDA/Triton-only kernels, OOM locally, or faster GPU tier needed).
- When using **`google-colab-cli`** for reproducible one-shot runs or **`googlecolab/colab-mcp`** for interactive kernel debugging.
- See [references/colab-cli-and-mcp.md](references/colab-cli-and-mcp.md) for setup, commands, and manual Colab/Kaggle fallback.

## Workflow

1. Confirm `docs/scoping-brief.md` specifies target GPU tier (`T4`, `L4`, `A100`, etc.), max runtime/budget, and that `protocol.md` is frozen.
2. Build a **deterministic, secret-safe code snapshot** before uploading anything — never blind-zip a dirty tree:
   ```sh
   python3 scripts/snapshot_manifest.py \
     --root . --out runs/<id>/snapshot-manifest.json \
     --pack runs/<id>/code-snapshot.tar.gz
   ```
   (On Windows PowerShell, use `python` or `py -3` and backtick `` ` `` line continuation; keep shell scripts sent to Linux Colab runtimes on **LF** line endings.) Confirm exit `0` (exit `2` means secret-like files matched). Record the archive SHA-256 and `git` dirty state in `runs/<id>/`.
3. Select the Colab interface:
   - **One-shot reproducible job:** `google-colab-cli` (`colab run --gpu <TIER> ...` — auto-tears down on finish unless `--keep` is set).
   - **Interactive notebook/kernel debugging:** `googlecolab/colab-mcp` (or `colab exec -s <session>` / `colab ssh -s <session>`).
4. Verify the remote environment before training: GPU model/VRAM (`nvidia-smi`), Python/CUDA/package versions, data archive SHA-256, and a **20-step real-data smoke test** (loss finite, peak VRAM safe, throughput logged).
5. Enforce CUDA & disconnect resilience:
   - Avoid device-side scalar conversions inside tight training loops (prevents CUDA sync deadlocks seen in `ant-4b`).
   - Save **resumable atomic checkpoints** (`model + optimizer + scheduler + RNG + step` + SHA-256 manifest) to persistent storage (e.g. Drive or mounted output dir) every ~20 minutes.
   - Run the same NaN/Inf and collapse canary checks as `local-training-apple-silicon`.
6. **Pull and verify before teardown:** download checkpoints, logs, metrics JSON, and environment snapshot locally, and confirm every SHA-256 matches before releasing the GPU runtime.
7. Confirm the remote session is stopped/released so compute units do not burn idle.

## Stop rules

- Stop if `snapshot_manifest.py` exits `2` (secret match) — exclude or remove the secret; do not upload blindly.
- Stop if remote GPU/VRAM differs from the requested tier, dataset hashes mismatch, or the 20-step smoke test hits OOM/NaN.
- Stop before releasing a `--keep` or MCP session until local artifact SHA-256 verification succeeds.
- Never print, commit, or embed Colab/Kaggle/Hugging Face tokens in notebooks or snapshot archives.

## Handoff

- **Requires:** `docs/scoping-brief.md` (`training_host: colab`), `leakage_audit.json`, frozen `protocol.md`, and Colab CLI/MCP auth (or manual fallback).
- **Produces:** `snapshot-manifest.json`, downloaded checkpoints + verified SHA-256 hashes, remote env dump, training logs, and confirmed runtime teardown.
- **Next:** `calibration-and-evaluation` (Stage 4).
- **On failure:** inspect logs, resume from last hash-verified checkpoint on a fresh runtime, or switch to documented manual Colab/Kaggle fallback.
