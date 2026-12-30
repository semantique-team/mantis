# Windows Local Training Profile (CUDA, WSL2, DirectML & CPU)

Use this checklist alongside [apple-silicon-and-profiles.md](apple-silicon-and-profiles.md) when running Stage 3a on a Windows workstation or laptop. The skill directory retains the ID `local-training-apple-silicon` for backwards compatibility with existing installs.

## 1. Choose Native Win32 vs WSL2 (Ubuntu)

| Setup | Best for | Key constraints |
| --- | --- | --- |
| **WSL2 (Ubuntu) + NVIDIA CUDA** | Most serious local GPU training (`PyTorch`, `torch.compile`, `triton`, `flash-attn`, `bitsandbytes`, `fork` workers) | Keep datasets and checkpoints on the WSL2 Linux filesystem (`~/...`), **not** `/mnt/c/...`, to avoid slow 9P cross-OS I/O. Limit host RAM in `%UserProfile%\.wslconfig` if needed so Windows stays responsive. |
| **Native Windows + NVIDIA CUDA** | Simple PyTorch / ONNX / LoRA jobs without Linux-only fused extensions | Uses `spawn` multiprocessing; Triton and several custom CUDA extensions may lack matching Win32 wheels; verify `nvidia-smi` driver compatibility with `torch.version.cuda`. |
| **Native Windows + DirectML / CPU** | AMD/Intel GPUs or CPU-only fine-tuning / probing | Operator coverage differs from CUDA; always run a real-shape 200-step probe and confirm the device is actually utilized rather than falling back to CPU. |

## 2. Memory, Precision, and Throughput Defaults

- **WDDM VRAM headroom:** on native Windows with a desktop attached to the GPU, the compositor and browsers consume VRAM. Probe real worst-case batches and leave headroom (or enable per-block activation checkpointing) rather than tuning right up to `nvidia-smi`'s total VRAM.
- **Prevent silent shared-RAM spillover (NVIDIA):** Windows WDDM can transparently spill CUDA allocations into system RAM instead of raising OOM, slowing training dramatically without crashing. Monitor dedicated GPU memory vs shared GPU memory in Task Manager or `nvidia-smi` during the 200-step probe.
- **Precision by GPU generation:**
  - Ampere or newer (compute capability `>= 8.0`, e.g. RTX 30xx/40xx/50xx, A-series): prefer `bf16` autocast (verify stability in the 200-step probe; usually avoids `GradScaler` underflow).
  - Older NVIDIA GPUs (e.g. Turing / RTX 20xx / GTX 16xx): use `fp16` with `GradScaler` (or `fp32` for numerically sensitive heads).
- **TF32 & matmul precision:** explicitly record `torch.backends.cuda.matmul.allow_tf32` / `torch.set_float32_matmul_precision(...)` in `runs/<id>/` config so runs stay reproducible across machines and PyTorch versions.
- **Disable `torch.compile` on native Win32 unless verified:** default Inductor/Triton backends commonly require Linux/WSL2. Use eager mode + `torch.inference_mode()` (eval) on native Windows, or move compilation to WSL2.
- **SDPA / attention backends:** test which PyTorch scaled-dot-product attention backend is active on your build rather than assuming FlashAttention is enabled.
- **Avoid GPU syncs in hot loops:** do not call `.item()`, `.cpu()`, or print per-step tensors every iteration.

## 3. DataLoader & Multiprocessing (`spawn`)

Native Windows has no `fork()`, so every DataLoader worker spawns a fresh Python interpreter:

- Always guard training entrypoints with `if __name__ == "__main__":` (mandatory under `spawn`).
- Sweep `num_workers` during the 200-step probe (start with `0`, `2`, `4`) — too many workers can exceed Windows commit/pagefile limits or slow down startup.
- Set `persistent_workers=True` when `num_workers > 0` to avoid respawning every epoch, and `pin_memory=True` on CUDA for faster host-to-device transfers.
- Avoid passing large unpicklable closures or open file handles into Dataset objects; open shard/LM files lazily inside each worker.
- Guard Unix-only imports such as `resource`, `fcntl`, `termios`, or `signal.SIGALRM` behind `sys.platform != "win32"` checks.

## 4. Stability, Power, and I/O Gotchas

- **Prevent sleep during multi-hour runs:** plug in AC power, disable standby on AC power (`powercfg /change standby-timeout-ac 0` and verify your laptop's Modern Standby / lid behavior), or call `ctypes.windll.kernel32.SetThreadExecutionState` inside a long-running launcher. Restore power settings afterward if desired.
- **Thermal & power mode:** set Windows power mode to *Best performance* on AC power and log GPU clocks/temperatures (`nvidia-smi --query-gpu=power.draw,clocks.sm,temperature.gpu,memory.used --format=csv`) so throttling does not masquerade as a code regression.
- **Windows Defender & Search Indexing:** real-time scanning on high-churn checkpoint/shard folders slows writes and can briefly lock files during replacement. Consider excluding your dedicated local run directory (if policy allows) and always save via `scripts/atomic_io.py`, which retries transient `PermissionError` during `os.replace` on Windows.
- **Short paths (`MAX_PATH`):** keep repos and data roots shallow (e.g. `C:\ml\project`) or enable Windows Long Paths; long nested run IDs inside Hugging Face caches or deep virtualenvs can break file opens.
- **UTF-8 and LF line endings:** Windows defaults vary (`cp1252`, CRLF). Pass `encoding="utf-8"` explicitly when reading/writing text/JSON/JSONL, and keep shell scripts / Colab snapshots on LF line endings (`.gitattributes`: `*.sh text eol=lf`).
- **Python invocation:** Windows often uses `python` or `py -3` instead of `python3`.

## 5. Quick Pre-Run Environment Check (PowerShell)

```powershell
# Confirm Python, GPU, PyTorch CUDA build, and WSL2 availability
py -3 --version
nvidia-smi
py -3 -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_capability(0) if torch.cuda.is_available() else None)"
```
