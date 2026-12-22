# Case Studies — Verified Evidence Behind MANTIS Rules

Every rule in MANTIS is anchored to real failures, measurements, or conventions from Semantique's open-source repositories and internal `factory`. No rule is speculative.

> **Repository rename note:** `moth-stt` was renamed to [`moth-20`](https://github.com/semantique-team/moth-20) on GitHub. Both names appear in historical docs (`moth-20/AGENTS.md` still references `moth-stt`).

## Primary Sources Inspected

- **ANT-4B & ANT-08B:** `semantique-team.github.io/content/articles/building-ant-4b-and-ant-08b.md`, `ant-4b/ant/calibration/calibrator.py`, `ant-4b/ant/evaluation/metrics.py`
- **Moth-20 (`0.8.1`, ex `moth-stt`) & MOTH-50 (`0.9.8-e023-r1`):** `semantique-team.github.io/content/articles/building-moth-and-moth-50.md`, `moth-20/AGENTS.md`, `moth-50/experiments/E-002-protocol.md`, `moth-50/tools/lm_corpus_overlap.py`, `moth-50/tools/upload_hf.py`, `moth-50/tools/publish_space.py`, `moth-50/CITATION.cff`, `moth-50/.zenodo.json`, `moth-50/paper/ARXIV.md`, `moth-50/paper/make_arxiv_bundle.py`
- **Internal `factory`:** `semantique-team.github.io/factory/AGENTS.md`, `factory/skills/experiment-log/SKILL.md`, `factory/skills/paper-writing/SKILL.md`

---

## Inherited Lessons (Rule → Verified Evidence)

| Stage / Skill | Rule | Real Evidence |
| --- | --- | --- |
| 0 `problem-scoping-and-budget` | Check fused kernels locally before coding training | `ant-4b`: `Qwen/Qwen3.5-4B` has 24/32 `GatedDeltaNet` layers needing CUDA/Triton (`flash-linear-attention`, `causal-conv1d`); M3 16 GB training stopped and moved to Colab/Kaggle. |
| 0 `problem-scoping-and-budget` | Budget total required files, not weights alone | `moth-20`: `19,706,289 B` (`19.7 MB` / `20 MB` ceiling) across 7 files. `moth-50`: `49,204,097 B` (`49.2 MB` / `50 MB` ceiling) across 7 files. |
| 0 `problem-scoping-and-budget` | Single canonical normalizer | `moth-20/AGENTS.md`: `stt.text.normalize` enforced across training, tokenizer, and scoring. |
| 1 `dataset-hygiene-and-leakage` | Audit auxiliary corpora (LM/retrieval) against eval sets | `moth-50` `lm_corpus_overlap.py` caught **900/960** `S1-dev` cues exact inside `E-031` LM corpus (`61.16%` 4-gram overlap vs `9.75%` on T-600), prompting `E-034c` clean rebuild and `R-S1-cal`. |
| 1 `dataset-hygiene-and-leakage` | Permissive licenses & explicit oversampling | `moth-cs` (`CC-BY-4.0`), `CV-IT` (`CC0`), `MLS-IT`/`LS-EN` (`CC-BY-4.0`), no commercial-API outputs or voice cloning; gold split repeated `×50`; `CS-FLEURS-READ` (`CC-BY-NC-4.0`) test-only and not redistributed. |
| 2 `pre-register-gates` | Freeze split, row count, normalizer, and seed | `ant-4b` moved from 40-row gate (`0.725` acc / `0.1553` ECE) → 392-row checkpoint → 648-row split (`0.739` / `0.0555`), making mixed comparisons invalid. |
| 2 `pre-register-gates` | Seed-mean statistic over separate per-seed vetoes | `moth-50` `E-011` P6 amendment: 2 seeds × 2 one-sided tests inflate false fails to ~10%; per-utterance seed mean fixes this. |
| 2 `pre-register-gates` | Unmatched baselines & reused-test disclosure | `moth-20`/`moth-50` scored Whisper large-v3-turbo (1.62 GB), Parakeet-TDT-0.6B-v3 (0.67 GB), and Canary-1B-v2 (3.92 GB) on identical manifests labeled unmatched; `T-600`/`S3` declared repeated reads. |
| 3a `local-training-apple-silicon` | 200-step real-data memory probe + checkpointing | `moth-50` `E-002` (M5 Pro 16 GB): per-block checkpointing cut peak **13.368 GB → 3.680 GB** (`3.461 → 4.473 s/step`). `E-023 R1` finished in `15.78 h` (s0) / `15.80 h` (s1), peak `9.82 GB`, 0 non-finite steps. |
| 3a `local-training-apple-silicon` | Multi-seed check for collapse failure modes | `moth-20` `E-036` emitted `"x"` on all 120 silence clips at seed 0; 4-seed `E-040` showed 4/8 replicates were clean (seed draw). |
| 3b `colab-agent-training` | Explicit snapshot instead of blind dirty zips & CUDA sync hygiene | `ant-4b`/`ant-08b`: uncommitted tree wasn't in `git archive`; Kaggle grabbed wrong archive; CUDA scalar conversions risked deadlocks. |
| 4 `calibration-and-evaluation` | Decode/LM fixes before retraining | `moth-20` `E-022`: decode recalibration recovered `−6.85 pp` T-600 / `−8.77 pp` T-S3 with unchanged weights; `0.8.1` (`E-031`) lifted rare-term ETA `28.4% → 46.9%` via LM alone (natural-term gate `432/817 >= 431`). |
| 4 `calibration-and-evaluation` | Temperature scaling & OOD risk/coverage | `ant-4b` `TemperatureCalibrator` + `risk_coverage`: `test_ece` `0.0555` / `0.0609` vs `ood_ece` `0.123` / `0.220` (`ant-4b` / `ant-08b`). |
| 5 `quantization-and-runtime-parity` | Gate-first on real shapes (never tiny models alone) | `ant-4b`: Metal 8-bit cut residency (`8.42 → 3.80/5.07 GB`) but broke accuracy (`0.725 → 0.325`, `27/40` flips, NaN/all-zero hidden states, 1 reboot) while a tiny synthetic Qwen3.5 model passed (`5.08e-02` max diff). MLX 0.8B 8-bit (`1.4 GB → 782 MB`, cosine `0.9953`) still awaits task gate; 4-bit (`424 MB`, cosine `0.7436`) disabled. |
| 5 `quantization-and-runtime-parity` | Profile before tuning | `ant-4b` M3 warm median dropped `~13,000 ms → 372 ms` (14 tok) / `373 ms` (53 tok) via single-pass fused encode, `inference_mode`, length bucketing, plain `fp16` load (avoiding `device_map="mps"` SIGTRAP). |
| 5 `quantization-and-runtime-parity` | Browser WASM parity, COOP/COEP, App Nap | `moth-20` `E-037` INT8 `+0.1574 pp` WER, `E-041` full Chromium T-600 `+0.7167 pp` (`151/600` differ). `moth-50` `S1-dev` tie `+0.34 pp`; 4-thread isolated `28.48×` vs non-isolated 1-thread `10.93–21.17×`; App Nap background tab `~4.0×` RTFx. |
| 6 `experiment-log-and-model-card` | Negative results, stop rules, append-only errata | `moth-20` (`E-012`, `E-013`, `E-023`, `E-029`, `E-033`, `E-034`) and `moth-50` (`E-024..E-027`, stop rule `D36`). `0.9.7 → 0.9.8` `D37` fixed `NOTICE` attribution with byte-identical runtime assets. |
| 7 `huggingface-model-release` | Dry-run, version-match guard, static Space over Gradio | `moth-50/tools/upload_hf.py` (refuses stale card/hash drift, dry-run default, env/keychain token, `--private`) and `publish_space.py` (static Space preserves client-side privacy; notes 1-thread fallback). |
| 8 `paper-and-arxiv-release` | Paper spine, clean arXiv tarball, `≤1,920`-char abstract, metadata sync | `factory/skills/paper-writing/SKILL.md` voice/spine; `moth-50/paper/make_arxiv_bundle.py` (excludes `main.pdf`, stages `main.bbl` + referenced files, recompiles in temp dir); `ARXIV.md` (trimmed 2,223 → 1,548 chars, `pdflatex` vs `tectonic` note); `CITATION.cff` + `.zenodo.json`. |

---

## Intentional Improvements Introduced by MANTIS v1

Where MANTIS goes **beyond** historical practice instead of only copying it:

1. **Left-shifted leakage blocking gate:** `leakage_audit.py` runs at Stage 1 before pre-registration, preventing late retractions like `moth-50`'s P2 audit.
2. **Pre-run MDE / power check:** catches sub-1-item thresholds (like `E-023` clause 2b's `0.72`-word `switch` gate) *before* Run 0.
3. **Full resumable checkpoint contract:** upgrades `ant-4b`'s weights-only atomic save to `model + optimizer + scheduler + RNG + step` with SHA-256 verification.
4. **Deterministic, secret-blocked cloud snapshots:** replaces manual zipping with `snapshot_manifest.py` (reproducible tarball, git dirty status, fail-closed secret scan).
5. **First-class agent-driven Colab workflow:** adds `colab-agent-training` via `google-colab-cli` and `googlecolab/colab-mcp` with verified pull-before-teardown.
6. **Live collapse canary:** detects repetitive/silence/single-class collapse *during* training rather than after a completed run.
7. **Automated pre-publish guards:** standalone zero-dep `verify_hf_stage.py` and `check_arxiv_bundle.py` turn repo-specific release scripts into reusable gates.
8. **Single end-to-end playbook:** `docs/lifecycle-playbook.md` consolidates Stage 0–6 (core) and Stage 7–8 (optional) into one navigable map instead of scattered docs.
