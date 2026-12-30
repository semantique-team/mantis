# Apple Silicon & Constrained Local Training Profile

## 1. Verified Reference Numbers

- **200-step memory probe (`moth-50`, `E-002`, Apple M5 Pro 16 GB, Whisper-base + 6 blocks, 6 × 30 s bucket):**
  - Without activation checkpointing: peak **13.368 GB**, median `3.461 s/step` (`51.31` padded audio-s/s).
  - With per-block activation checkpointing: peak **3.680 GB**, median `4.473 s/step` (`40.08` padded audio-s/s).
  - Zero non-finite steps in 200 steps.
- **Full local run (`moth-50`, `E-023 R1`, `bf16`, EMA `0.9998`, 40k steps):**
  - Seed 0: **15.78 h**, peak **9.82 GB**, zero non-finite steps.
  - Seed 1: **15.80 h** (confirming reproducible wall time and memory).
- **When NOT to train locally (`ant-4b`, Apple M3 16 GB):**
  - Hybrid `GatedDeltaNet` layers lacked fused MPS kernels; local run was stopped and moved to hosted GPUs.

## 2. Resumable Checkpoint Contract

ANT-4B saved only model head weights (`ant_head.pt`) atomically — meaning any dropped session still forced restarting from scratch. Always save the **full resumable bundle**:

1. `model` weights (and EMA shadow weights if used)
2. `optimizer` state dict
3. `scheduler` state dict
4. `rng` state (Python, NumPy, PyTorch CPU/MPS/CUDA)
5. `step` / `epoch` / `seed` / best metric
6. `manifest.json` written atomically last via `atomic_io.write_checkpoint_manifest(...)`

Write every file via temp + `fsync` + `os.replace` so a mid-write crash leaves the previous checkpoint intact. Verify with `atomic_io.py verify-manifest` before resuming.

## 3. Collapse Canary Checklist

Run a tiny fixed probe every eval interval (takes seconds):

- **Speech / ASR:** 20–120 silence or pure-noise clips — flag if emissions become non-empty repetitive tokens (e.g. `moth-20 E-036` emitted `"x"` on all 120 silence clips at seed 0; 4-seed `E-040` showed 4/8 replicates were clean).
- **Classification / decision:** check predicted class histogram on a balanced validation slice — flag if entropy collapses or >95% predict a single class.
- **Regression / ranking:** check output variance and NaN/Inf count.

## 4. Platform Gotchas

- **macOS:** use AC power and `caffeinate -i <cmd>` for overnight runs; keep display/lid policy sane so the host does not sleep.
- **Windows / cross-platform:** see [windows-training-profile.md](windows-training-profile.md) for CUDA/WSL2/DirectML setup, `DataLoader` `spawn` tuning, sleep prevention, WDDM headroom, and Defender I/O gotchas. Avoid Unix-only imports like `resource` in training entrypoints unless guarded by platform checks (`moth-20/AGENTS.md`).
- **Random init vs pretrained:** under strict laptop compute budgets, verify scratch training early — `moth-50` observed random initialization still at ~99% dev WER after 4,000 steps.
- **Do not commit binaries:** add checkpoints, shards, and raw media to `.gitignore`; commit only configs, logs, hashes, and metrics.
