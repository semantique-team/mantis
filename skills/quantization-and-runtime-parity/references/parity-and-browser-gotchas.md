# Quantization Failures, Runtime Parity, and Profiling Gotchas

## 1. Real Quantization Failures (`ant-4b`, `ant-08b`)

- **Metal 8-bit via `transformers` (DISABLED):**
  - Cut residency from `8.42 GB` to `3.80 GB` (`bf16`) / `5.07 GB` (`fp16`), **and broke the model**: 40-row accuracy fell `0.725 → 0.325` with `27/40` argmax flips and NaN probability deltas.
  - Hidden states turned **all-zero under `fp16`** and **NaN under `bf16`**.
  - **Tiny-model false positive:** on a small synthetic Qwen3.5 text model, the same quantizer looked numerically correct (max deviation `5.08e-02`, no NaN/zeros). Always gate on real model shapes.
  - Reloading the saved pre-quantized checkpoint lacked `quantization_config`, hung/segfaulted in MPS copy/cast, and loading/quantizing 4B on 16 GB unified memory caused one hard reboot.
- **MLX 0.8B backend (diagnostic first, gate before default):**
  - Two port bugs caught early: `TokenizerWrapper` exposes `encode()` rather than being callable; hidden states required casting to `mx.float32` before NumPy conversion.
  - Hidden-state cosine vs unquantized MLX: 8-bit `1.4 GB → 782 MB` (cosine `0.9953`, plausible — still requires task accuracy gate before replacing default); 4-bit `424 MB` (cosine `0.7436`, experimental and disabled).

## 2. Browser / WASM Parity & Threading (`moth-20`, `moth-50`)

- **INT8 cost (Python, same checkpoint & LM):**
  - `moth-20` (`E-037`, 3,939 clips): `+0.1574 pp WER` (`22.8596% → 23.0170%`, CI `[+0.0539, +0.2664]`; `fp32` package would be `54.16 MB`, violating the 20 MB ceiling).
  - `moth-50` (`E-023 R1`, dev-macro): `+0.0641 pp` s0 / `−0.0177 pp` s1 (CI includes zero).
- **Full Chromium WASM parity:**
  - `moth-20` (`E-041`, T-600): JS and Python decoders matched exactly on identical logits, yet the **full pipeline** drifted `+0.7167 pp WER` (`24.0826% → 24.7993%`, `151/600` hypotheses differ; unseen S3 `+1.53 pp WER`, `−2.82 pp ETA`).
  - `moth-50` (`S1-dev`): `+0.34 pp` (`[−0.13, +0.79]`, statistical tie); residual drift traced to **VAD segmentation**, not resampling.
- **Cross-origin isolation (COOP/COEP):** public static hosts without COOP/COEP disable `SharedArrayBuffer`, dropping WASM to **1 thread** (`moth-50`: `28.48×` RTFx isolated 4-thread vs `10.93× / 19.74× / 21.17×` non-isolated 1-thread at 5 / 10 / 20 s).
- **macOS App Nap gotcha:** background Chromium tabs throttle severely (`~4.0×` RTFx in `browser-run-0.9.8.json`). Always state tab visibility/foreground state in browser benchmarks.

## 3. Profile Before Tuning (`ant-4b`)

- Initial M3 warm latency: `~13,000 ms` (double encode dominated profile).
- Fixes: single-pass fused encode (context + candidates), `torch.inference_mode`, length bucketing (`64/128/256/512/1024`), and plain `fp16` load (avoiding `device_map="mps"` SIGTRAP in malloc).
- Result: `372 ms` (14 tok) / `373 ms` (53 tok) warm (~8× speedup), `1,681 ms` cold compile. Long inputs (`210` tok → `1,446 ms`, `418` tok → `2,866 ms`) hit the linear-attention reference-kernel floor, pointing to MLX rather than further PyTorch tuning.

## 4. Windows Serving, Quantization, and Parity Gotchas

- **Verify the active ONNX Runtime Execution Provider (EP):** log `session.get_providers()` at startup. A missing CUDA/cuDNN DLL or DirectML package can silently fall back to `CPUExecutionProvider`, invalidating GPU latency numbers.
- **DirectML vs CUDA parity:** `DmlExecutionProvider` (AMD/Intel/NVIDIA on Windows) has different operator fusion and `fp16`/`int8` kernel behavior than `CUDAExecutionProvider`. Always run `compare_quant_gate.py` against the exact EP you ship.
- **`int8` dynamic quantization on CPU/DirectML:** check whether `MatMulInteger`/`DynamicQuantizeLinear` ops execute efficiently on the target Windows EP or trigger costly graph-partition CPU↔GPU copies.
- **`torch.compile` on native Windows:** Triton-backed compilation is commonly unavailable on native Win32 Python; benchmark eager `torch.inference_mode()` on native Windows or test compilation inside WSL2 (Ubuntu).
- **Power mode & cold-start variance:** record AC power status, Windows power mode (*Best performance*), and warm vs cold timings separately; Defender real-time scanning on first model load can skew cold-start benchmarks.
