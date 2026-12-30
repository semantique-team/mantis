---
name: quantization-and-runtime-parity
description: Use before claiming any quantized (int8/4-bit), converted, or exported (ONNX/WASM/MLX/CoreML) model number, or when profiling latency and memory on target hardware.
---

Enforce the gate-first rule: no quantized or exported figure counts until it passes parity against a fresh real-shape `fp32`/`fp16` reference.

## When to use

- Stage 5 after a checkpoint passes Stage 4 evaluation.
- Whenever changing precision (`fp16`, `bf16`, `int8`, `4-bit`), serving stack (MPS, MLX, CUDA, DirectML, ONNX Runtime, WASM), or bundle packaging.
- When diagnosing latency or memory regressions on the target device.

## Workflow

1. Generate a **fresh unquantized reference** (`fp32` or `fp16`) on the exact same manifest, IDs, and normalizer as the candidate — **on real model shapes** (never trust tiny synthetic test models alone).
2. Convert/quantize the candidate artifact and export its predictions/probabilities JSONL using the **real target runtime** (not just Python emulation).
3. Run [scripts/compare_quant_gate.py](scripts/compare_quant_gate.py):
   ```sh
   python3 scripts/compare_quant_gate.py \
     --ref runs/<id>/ref_fp16.jsonl --cand runs/<id>/cand_int8.jsonl \
     --max-metric-drop 0.005 --max-ece-delta 0.02 \
     --bundle-dir release/ --max-bytes 50000000 \
     --out runs/<id>/quant_gate.json
   ```
   (Use `--score-field wer --direction lower` for rate/loss metrics.)
4. Inspect every section of `quant_gate.json`: numeric errors (NaN/Inf/all-zero), metric delta, ECE delta, argmax flip count/IDs, and total required bundle bytes with SHA-256 per file.
5. For browser/WASM/edge targets, run **end-to-end runtime parity** on the full pipeline (resampling, VAD, feature extraction, decoder) — see [references/parity-and-browser-gotchas.md](references/parity-and-browser-gotchas.md). Measure cold load, warm latency, and 1-thread vs multi-thread throughput.
6. **Profile before tuning** when latency misses `scoping-brief.md` targets: eliminate duplicate passes, wrap inference in `torch.inference_mode` (or equivalent), apply length bucketing, and verify whether backend kernels (or Windows ONNX execution-provider fallback, `torch.compile`, or laptop power mode) are the actual floor.

## Stop rules

- Stop and keep the quantized/exported path **OFF** if `compare_quant_gate.py` exits `2` (any NaN/Inf/all-zero output, metric/ECE tolerance breach, or byte ceiling overflow).
- Stop if hidden-state cosine similarity is treated as a final pass — hidden-state checks are diagnostics only, never substitutes for the decision/task quality gate.
- Stop if a browser/WASM run was measured only in a foreground isolated tab while shipping to a non-isolated static host (measure non-isolated 1-thread too).

## Handoff

- **Requires:** Stage 4 winning checkpoint, frozen eval split, and `scoping-brief.md` byte/latency ceilings.
- **Produces:** `quant_gate.json`, runtime parity/throughput report, profiling notes, and verified release bundle directory.
- **Next:** `experiment-log-and-model-card` (Stage 6).
- **On failure:** ship the unquantized reference if within ceiling, disable the broken quantization backend, or port runtime (e.g. PyTorch MPS → MLX/ONNX) and re-run Stage 5.
