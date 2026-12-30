# Hugging Face Hub & Static Space Release Guide

Grounded in `moth-50/tools/upload_hf.py` and `moth-50/tools/publish_space.py`.

## 1. Pre-Upload Guard Principles (`upload_hf.py`)

- **Dry-run by default:** print every file, byte count, truncated SHA-256, and target repo visibility without network calls.
- **Version-match check:** *"A card that documents a different release is worse than no card: it publishes true numbers for the wrong artifact."* `verify_hf_stage.py` requires the release version to appear in `MODEL_CARD.md`'s H1 heading or YAML frontmatter.
- **Never edit release files by hand:** rebuild from the export script and re-run verification if anything changes.
- **Token order:** read `HF_TOKEN` (or `HUGGING_FACE_HUB_TOKEN`) from environment (`$env:HF_TOKEN` in PowerShell), else `huggingface_hub.get_token()` (from `hf auth login`), else refuse. Never save tokens in the repo or print them to chat logs.
- **Private-first staging:** create/push `--private` first; inspect rendered card and downloaded hashes before flipping public.

## 2. Static Space vs Gradio (`publish_space.py`)

- For models running in the browser (ONNX Runtime Web / WASM / WebGPU), **ship a static Space**, not Gradio. A Gradio Space runs inference on Hugging Face's server CPU and contradicts the local-only privacy story.
- **COOP/COEP caveat:** public Hugging Face static Spaces do not send `Cross-Origin-Opener-Policy` / `Cross-Origin-Embedder-Policy` headers by default → no `SharedArrayBuffer` → WASM silently drops to **1 thread**. Measure and document 1-thread throughput on the staged build.
- Keep `ort.wasm.min.mjs`, `ort-wasm-simd-threaded.mjs`, and `ort-wasm-simd-threaded.wasm` together in the expected relative directory so dynamic imports resolve.
- Stage the Space into a temp folder, copy the verified release binaries + `config.json` + `NOTICE`, re-check SHA-256 hashes, serve locally (`python3 -m http.server 8767 --bind 127.0.0.1`), and smoke-test before pushing.
- Have the browser runtime verify each downloaded asset's SHA-256 against `config.json` before running inference.

## 3. Dataset Repo Hygiene

- Confirm consent and redistribution terms for every split before upload.
- Keep `CC-BY-NC` or restricted third-party benchmarks out of redistributed archives (document how users reproduce evaluation independently, as `moth-50` did for `CS-FLEURS-READ`).
- Pin dataset versions with git tags / HF revisions and cross-link from `MODEL_CARD.md`, `CITATION.cff`, and `.zenodo.json`.

## 4. Minimal Upload Example (Run Only After Approval)

```sh
# 1. Authenticate safely without shell history
hf auth login

# 2. Verify local stage (zero network)
python3 scripts/verify_hf_stage.py --release-dir release/ \
  --manifest release/config.json --card MODEL_CARD.md

# 3. Upload staged repo privately using huggingface_hub (or hf upload)
hf upload <org>/<repo> release/ . --repo-type model --private
hf upload <org>/<repo> MODEL_CARD.md README.md --repo-type model
```

Verify current `hf` CLI syntax with `hf --help` before running. On Windows, invoke `py -3` (or `python`) in place of `python3` and verify release assets retain exact byte hashes (disable Git CRLF conversion on release manifests via `.gitattributes` if tracked).
