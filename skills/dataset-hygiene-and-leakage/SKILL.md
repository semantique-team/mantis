---
name: dataset-hygiene-and-leakage
description: Use when building, splitting, augmenting, or auditing training, validation, test, or auxiliary datasets (LM corpora, retrieval pools, glossaries) to prevent data leakage and license violations.
---

Prevent silent contamination and licensing defects *before* pre-registration or training.

## When to use

- Before freezing train/dev/test splits or building derived corpora (LM text, retrieval indexes, glossaries, BPE tokenizers).
- Whenever adding a new dataset, synthetic/TTS data, oversampling multiplier, or noise-mixed copy.
- Not for tuning hyperparameters or changing an already-frozen evaluation protocol (log a new split/dataset version instead).

## Workflow

1. Assign every dataset an explicit **role** using [references/split-and-license-checklist.md](references/split-and-license-checklist.md):
   - `train`, `dev/ranking`, `veto`, `reused comparability`, `external test`, or `diagnostic`.
   - Split by **speaker, entity, session, or time** — never random row splits when groups repeat.
2. Verify **hard exclusions**: no eval/test/veto rows in train, no non-commercial (e.g. `CC-BY-NC`) data in commercial training, no synthetic/TTS data in test sets, and no commercial-API outputs or unauthorized voice cloning in labels or LM text.
3. Validate row integrity up front (reject missing fields, `< 2` candidates for choice tasks, out-of-range labels, corrupt/zero-length media, or non-normalized text).
4. Record deterministic **data recipes** in `data/sources.lock.json` (URLs, pinned revisions, SHA-256 hashes, clip/row counts, hours, licenses, noise SNRs, and oversampling multipliers such as `×50` gold repeat).
5. Run [scripts/leakage_audit.py](scripts/leakage_audit.py) across **every** train and auxiliary corpus (LM, retrieval, glossaries) against **every** dev, veto, and test set:
   ```sh
   python3 scripts/leakage_audit.py \
     --corpus data/lm_corpus.jsonl \
     --set dev=data/dev.jsonl --set test=data/test.jsonl \
     --n 4 --spans-field en_spans --fail-on-exact \
     --out runs/hygiene/leakage_audit.json
   ```
6. Inspect exact matches, unique/occurrence n-gram shares, top shared grams, and span/term count buckets (`0 / 1 / >= 2`). Commit the JSON report.
7. If any leak is found, rebuild the contaminated corpus cleanly, withdraw any prior metrics scored with it, and add a clean ranking/dev set if needed.

## Stop rules

- Stop if `leakage_audit.py` exits `2` (`exact_matches > 0` or unexplained high n-gram overlap).
- Stop if any training source lacks a verified permissive license or contains commercial-API / unconsented synthetic output.
- Stop if eval/test rows are edited after recording or freeze; bump the set version and never mix old and new numbers.

## Handoff

- **Requires:** `docs/scoping-brief.md` (normalizer and task definition) and candidate raw sources.
- **Produces:** validated split manifests, `data/sources.lock.json`, license table, and `leakage_audit.json`.
- **Next:** `pre-register-gates` (Stage 2).
- **On failure:** remove leaking items/sources, rebuild affected derived assets (LM/tokenizer/shards), and document any withdrawn metrics in `experiment-log-and-model-card`.
