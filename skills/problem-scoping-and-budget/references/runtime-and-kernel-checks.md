# Runtime and Kernel Compatibility Checks

Check these items *before* writing training loops or assuming local hardware can train or serve a backbone.

## 1. Hybrid and Custom Kernel Check

Modern small backbones increasingly mix standard attention with linear-attention, state-space, or custom-conv layers.

- List every custom op or layer type in the model config (e.g. `GatedDeltaNet`, Mamba/SSM blocks, sparse MoE, custom rotary/flash ops).
- Verify whether your local device backend (Apple MPS, MLX, CPU, ROCm) has native fused kernels — not just a silent reference PyTorch fallback.
- **Real failure mode (`ant-4b`):** `Qwen/Qwen3.5-4B` has 24/32 `GatedDeltaNet` layers whose fused kernels (`flash-linear-attention`, `causal-conv1d`) are CUDA/Triton-only. Running training on Apple M3 16 GB fell back to pure PyTorch and was abandoned in favor of hosted Colab/Kaggle GPUs (`mlx` is used only for serving/conversion of the smaller 0.8B model).
- **Rule:** run a 10–20 step timing probe on real sequence lengths before committing to local training. If throughput is unacceptable or kernels are missing, record `training_host: colab` in `scoping-brief.md`.

## 2. Total Package Budget Accounting

Never budget model weights alone. Count **every required runtime file**:

| Category | Examples |
| --- | --- |
| Core weights | `model.int8.onnx`, quantized safetensors, adapter/head `.pt` |
| Auxiliary models | `silero_vad.onnx`, tokenizer/SentencePiece model |
| Language/search assets | `lm_bpe3.bin`, retrieval index, glossary |
| Feature/lookup tables | `mel_filters.bin`, `vocab.json` |
| Contract & legal | `config.json` (with SHA-256 hashes), `NOTICE` |

Keep explicit headroom (e.g. ≥ 1–5% below the hard ceiling) so a later `NOTICE` update or minor LM adjustment does not break the ceiling.

## 3. Target Runtime Reality Check

| Runtime | Key constraint to verify up front |
| --- | --- |
| Browser ONNX Runtime Web (WASM) | Static hosts without COOP/COEP headers have no `SharedArrayBuffer` and drop to **1 thread**. Measure 1-thread RTFx early. |
| Apple Silicon MPS (`transformers`) | Test loading plain `fp16`/`bf16` without `device_map="mps"`; some stacks crash with malloc SIGTRAP. Verify quantization kernels on real shapes, not tiny synthetic models. |
| Apple Silicon MLX | Verify tokenizer call signatures (`encode()` vs callable) and explicit `float32` casts before NumPy interop. |
| CPU-only deployment | Measure cold-start load time, peak RSS, and steady-state latency at realistic sequence lengths. |

## 4. Packaging Contract Pattern

Follow the fixed-manifest pattern (modeled on Moth's 7-file contract):

- Define the exact required filenames in `config.json` alongside byte size and SHA-256 hash.
- Verify every file's hash at runtime load time before accepting inference requests.
- Keep `NOTICE` inside the contract so third-party attributions travel with the weights everywhere.
