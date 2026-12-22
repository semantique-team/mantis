---
name: huggingface-model-release
description: Use optionally (Stage 7) when publishing a verified model package, dataset, or static browser demo Space to Hugging Face Hub with SHA-256, version-match, secret, and dry-run checks.
---

Publish only hash-verified, version-matched, secret-free releases to Hugging Face Hub — dry-run first, private first, explicit approval before pushing.

> **Optional stage (Stage 7):** Skip this skill if you distribute internally or via git releases only.

## When to use

- After Stage 6 (`experiment-log-and-model-card`) produces a verified release folder, `NOTICE`, and `MODEL_CARD.md`.
- When publishing weights (Model repo), permissive datasets (Dataset repo), or a client-side browser demo (static Space).
- Not for pushing unverified checkpoints, `CC-BY-NC` datasets, or Gradio wrappers that misrepresent local-first privacy.

## Workflow

1. Run the **local dry-run guard** before touching the network using [scripts/verify_hf_stage.py](scripts/verify_hf_stage.py):
   ```sh
   python3 scripts/verify_hf_stage.py \
     --release-dir runs/<id>/release-<ver> \
     --manifest runs/<id>/release-<ver>/config.json \
     --card MODEL_CARD.md --max-bytes <ceiling> \
     --out runs/<id>/hf-dry-run.json
   ```
   (If your manifest uses a different file, pass that JSON containing `version` and `files: {name: {sha256, bytes}}`.)
2. Verify credential hygiene: use `HF_TOKEN` from the environment or a stored `hf auth login` session — never hardcode, echo, or commit tokens.
3. For **Dataset repos**, confirm every redistributed file matches its license (`CC0`, `CC-BY-4.0`, etc.) and exclude `CC-BY-NC` / private raw assets — see [references/hf-hub-and-static-spaces.md](references/hf-hub-and-static-spaces.md).
4. For **local-first browser demos**, use a **static Space** (not Gradio) so user data never leaves the browser. Stage and check locally first, and measure 1-thread fallback throughput (no COOP/COEP headers on default static Spaces).
5. **Ask the user for explicit approval**, then upload with `--private` first (`huggingface_hub` / `hf` CLI), uploading `MODEL_CARD.md` as `README.md` alongside the verified release files.
6. Verify the staged repo before switching public: download key files back and check SHA-256, verify the model card renders cleanly, and smoke-test any static Space in a fresh browser tab.
7. After optional Stage 8 assigns an arXiv ID or Zenodo DOI, update `README.md` and `CITATION.cff` pointers.

## Stop rules

- Stop if `verify_hf_stage.py` exits `2` (SHA-256 drift, missing `NOTICE`, card version mismatch, ceiling exceeded, or secret filename found).
- Stop before any `--push`, visibility flip to `public`, or tag creation without explicit user confirmation in the current conversation.
- Stop if a Gradio Space is proposed for a model marketed as private / in-browser (use a static Space instead).

## Handoff

- **Requires:** Stage 6 verified release folder, asset manifest JSON, `NOTICE`, and version-matched `MODEL_CARD.md`.
- **Produces:** `hf-dry-run.json` and, upon approval, published Hugging Face Model / Dataset / static Space URLs + post-upload verification record.
- **Next:** *(optional)* `paper-and-arxiv-release` (Stage 8), or complete.
- **On failure:** keep repo private (or unpushed), fix the release folder or card locally, and re-run `verify_hf_stage.py`.
