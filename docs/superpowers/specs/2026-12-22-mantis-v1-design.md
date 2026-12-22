# MANTIS v1 Design Specification

- **Date:** 2026-12-22
- **Status:** Draft for user review (pre-implementation)
- **Organization:** Semantique (`semantique-team`)
- **License:** Apache-2.0
- **Repository language:** English (replacing the initial Italian `README.md` brief)

## 1. Purpose and Scope

MANTIS is a standalone, open-source repository of **10 modular agent skills** (8 core lifecycle skills + 2 optional publishing skills) for designing, training, calibrating, evaluating, quantizing, documenting, and optionally releasing **small local AI models** to Hugging Face and arXiv using a rigorous, reproducible workflow.

It is compatible with OpenCode, Claude Code, Antigravity, and Codex via the standard Agent Skills layout (`skills/<skill-id>/SKILL.md`). It has **zero third-party runtime dependencies**: all supporting scripts use Python 3.10+ standard library only, and the installer uses POSIX `sh`.

### Relationship to `semantique-team/factory`

- `factory` remains internal to Semantique and owns `brand-identity`, `research-journal`, `paper-writing`, `experiment-log` (generic/internal), and agents (`frontend`, `the-thinker`).
- `mantis` is **self-contained** with zero dependency on `factory`. It includes its own ML-specific `experiment-log-and-model-card` skill (with negative results, asset SHA-256 manifests, `NOTICE` verification, and `MODEL_CARD.md` Honest Limits) and an optional `paper-and-arxiv-release` skill focused on reproducible ML preprints and arXiv packaging (extending the question–method–results–limitations spine with CIs, generated tables, `CITATION.cff`, and bundle checks), without duplicating `brand-identity` or `research-journal`.

### Explicit Non-Goals for v1

- No installable Python package (`pyproject.toml` / PyPI) or external deps (`numpy`, `scipy`, `torch`).
- No per-client plugin marketplace manifests (`.claude-plugin/`, Antigravity plugin wrapper, etc.) — deferred to v2 if needed.
- No 11th meta-orchestrator skill; the end-to-end guide lives in `docs/lifecycle-playbook.md` plus `Handoff` sections in every `SKILL.md`.
- No git remote creation or push until explicit user confirmation at the end of implementation. Local `git init` happens at implementation start.

## 2. Repository Layout

```text
mantis/
├── LICENSE                                       # Apache-2.0
├── README.md                                     # English overview, lifecycle diagram, roster, install
├── AGENTS.md                                     # Repo conventions, checks, strict git policy
├── install.sh                                    # POSIX sh installer (copy/symlink; multi-agent)
├── docs/
│   ├── lifecycle-playbook.md                     # End-to-end Stage 0 -> 6 guide for a new model
│   ├── case-studies.md                           # Verified rule -> ANT/Moth/factory evidence map
│   └── superpowers/specs/
│       └── 2026-12-22-mantis-v1-design.md        # This specification
├── skills/
│   ├── problem-scoping-and-budget/
│   │   ├── SKILL.md
│   │   ├── references/runtime-and-kernel-checks.md
│   │   └── templates/scoping-brief.md
│   ├── dataset-hygiene-and-leakage/
│   │   ├── SKILL.md
│   │   ├── references/split-and-license-checklist.md
│   │   └── scripts/leakage_audit.py
│   ├── pre-register-gates/
│   │   ├── SKILL.md
│   │   ├── references/protocol-amendments.md
│   │   ├── templates/protocol.md
│   │   └── scripts/bootstrap_ci.py
│   ├── local-training-apple-silicon/
│   │   ├── SKILL.md
│   │   ├── references/apple-silicon-and-profiles.md
│   │   └── scripts/atomic_io.py
│   ├── colab-agent-training/
│   │   ├── SKILL.md
│   │   ├── references/colab-cli-and-mcp.md
│   │   └── scripts/snapshot_manifest.py
│   ├── calibration-and-evaluation/
│   │   ├── SKILL.md
│   │   ├── references/risk-coverage-and-ood.md
│   │   └── scripts/ece_calibration.py
│   ├── quantization-and-runtime-parity/
│   │   ├── SKILL.md
│   │   ├── references/parity-and-browser-gotchas.md
│   │   └── scripts/compare_quant_gate.py
│   ├── experiment-log-and-model-card/
│   │   ├── SKILL.md
│   │   ├── references/notice-and-honest-limits.md
│   │   └── templates/
│   │       ├── experiment-entry.md
│   │       ├── ledger.md
│   │       └── MODEL_CARD.md
│   ├── huggingface-model-release/                # Optional Stage 7
│   │   ├── SKILL.md
│   │   ├── references/hf-hub-and-static-spaces.md
│   │   └── scripts/verify_hf_stage.py
│   └── paper-and-arxiv-release/                  # Optional Stage 8
│       ├── SKILL.md
│       ├── references/paper-voice-and-arxiv-checklist.md
│       ├── templates/
│       │   ├── ARXIV.md
│       │   └── CITATION.cff
│       └── scripts/check_arxiv_bundle.py
└── tests/
    ├── test_skills_schema.py                     # Schema, line budget, links, README roster sync
    └── test_scripts.py                           # Stdlib unittest suite for all 8 scripts + installer
```

## 3. Authoring Conventions

Every `SKILL.md` must satisfy:

1. **YAML frontmatter:** only portable Agent Skills fields — `name` (exact match to lowercase kebab-case directory name) and `description` (non-empty, trigger-oriented: `"Use when..."`).
2. **Length budget:** body (excluding frontmatter) ≤ 100 lines. Move tables, hardware matrices, command cookbooks, and empirical examples into `references/`.
3. **Structure:**
   - One-sentence purpose statement.
   - `## When to use` (and when not to).
   - `## Workflow` (numbered, imperative, concrete steps with explicit gates and tool invocations).
   - `## Stop rules` (conditions where the agent must stop, pivot, or escalate instead of continuing silently).
   - `## Handoff` (`Requires`, `Produces`, `Next`, `On failure`).
4. **Voice:** adapted from `factory/AGENTS.md` and `factory/skills/paper-writing/SKILL.md` — imperative, concrete, no hype, no filler, every rule grounded in real failure modes.
5. **Self-containment:** scripts never import from other skills or third-party packages. Copying a single `skills/<id>/` directory into another repository leaves it fully functional.

## 4. End-to-End Lifecycle Flow (`docs/lifecycle-playbook.md`)

`docs/lifecycle-playbook.md` provides the unified, copyable guide for launching a brand-new model from scratch:

```text
Stage 0: problem-scoping-and-budget       -> scoping-brief.md
         [gate: deployment contract, single normalizer, kernel/runtime viable]
            │
            ▼
Stage 1: dataset-hygiene-and-leakage      -> split manifest + leakage_audit.json + license table
         [gate: 0 exact leaks, n-gram overlap reviewed, permissive licenses]
            │
            ▼
Stage 2: pre-register-gates               -> protocol.md (committed before Run 0)
         [gate: hashes pinned, seed-mean rule, power/MDE check, veto gate & stop rule]
            │
            ▼
Stage 3: Training (explicit fork)
         ├─ local-training-apple-silicon  -> 200-step probe -> resumable atomic run + logs
         └─ colab-agent-training          -> snapshot_manifest -> colab CLI/MCP run -> verified pull & teardown
         [on CUDA-only kernels/OOM: route to colab-agent-training; on collapse: canary + multi-seed]
            │
            ▼
Stage 4: calibration-and-evaluation       -> temp scaling, ECE/NLL/Brier, risk/coverage, subgroup & OOD
         [gate: check decode/LM/threshold fix before retraining; paired bootstrap CI vs baseline]
            │
            ▼
Stage 5: quantization-and-runtime-parity  -> quant gate report + runtime parity + byte check
         [gate: fresh fp32/fp16 ref on real shapes, tolerances met, ≤ byte ceiling]
            │
            ▼
Stage 6: experiment-log-and-model-card    -> experiment entry, ledger row, SHA-256 manifest, NOTICE, MODEL_CARD.md
         [core lifecycle complete — loop back to 1–5 for next hypothesis, or archive line cleanly on stop rule]
            │
            ▼ (optional — skip if distributing internally or via git releases only)
Stage 7: huggingface-model-release        -> [OPTIONAL] verified HF Model/Dataset/static Space release
         [gate: version-matched card, SHA-256 verified, dry-run reviewed, private-first, token from env/keychain]
            │
            ▼ (optional — skip if not writing a paper or preprint)
Stage 8: paper-and-arxiv-release          -> [OPTIONAL] preprint, CITATION.cff, Zenodo metadata, arXiv .tar.gz
         [gate: tables from real artifacts, honest limits, clean-dir rebuild, <=1,920-char plain-text abstract]
```

**Core vs optional stages:** Stages **0–6** form the complete engineering workflow and are sufficient on their own for local/internal models. Stages **7** (`huggingface-model-release`) and **8** (`paper-and-arxiv-release`) are **explicitly optional** — skip Stage 7 if you are not publishing weights/datasets/demos on Hugging Face Hub, and skip Stage 8 if you are not writing a technical report or arXiv preprint (most product and hobby models stop at Stage 6 or Stage 7). Stage 8 can also run independently of Stage 7 (referencing a git release or Zenodo archive instead of Hugging Face).

It also includes:
- A copyable project kickoff checklist (`docs/scoping-brief.md`, `data/sources.lock.json`, `EXPERIMENTS.md`, `runs/<id>/`).
- A failure-routing table (leak found, kernel CUDA-only, OOM, non-finite loss, silence/constant collapse, underpowered gate, quant gate fail, browser parity drift, `NOTICE` mismatch, stop rule hit).
- Explicit **compute-proportionality guidance**: 1 seed for fast screening; ≥ 2 seeds with seed-mean for promotion, final recipe, or collapse diagnosis.

## 5. Key Improvements Over Historical ANT / Moth Workflows

MANTIS intentionally shifts late discoveries left into blocking gates and closes gaps left open in ANT and Moth:

| Historical issue | Prior practice | MANTIS v1 improvement |
| --- | --- | --- |
| 900/960 `S1-dev` leak (`moth-50`) | Caught in review P2 after runs; withdrew `E-034 B` / `E-011` `S1-dev` numbers | Blocking Stage 1 `leakage_audit.py` across train, eval, and auxiliary corpora before pre-registration |
| Drifting splits & underpowered gates (`ant-4b`, `moth-50`) | 40 → 392 → 648 rows; 2 seeds × 2 one-sided tests (~10% false fail); 0.72-word clause 2b (`D26`) | Stage 2 enforces pinned hashes, seed-mean statistic, and explicit MDE / power check before Run 0 |
| CUDA-only kernel trap (`ant-4b`) | Local M3 run launched then abandoned (`GatedDeltaNet`) | Stage 0 kernel compatibility check routes immediately to `colab-agent-training` |
| Non-resumable training (`ant-4b`) | Atomic write for head weights only; optimizer state omitted | Resumable checkpoint contract (weights + optimizer + scheduler + RNG + step) written atomically with SHA-256 metadata |
| Ad-hoc dirty zips to cloud (`ant-4b`/`08b`) | Manual zipping of uncommitted tree; wrong archive read on Kaggle | `snapshot_manifest.py` produces deterministic SHA-256 manifest, git status, and secret-file block |
| Silent collapse (`moth-20 E-036`) | `"x"` emitted on 120 silence clips, caught post-run | Periodic collapse canary during training + multi-seed verification |
| Quant & browser drift (`ant-4b`, `moth-20`) | Metal 8-bit reboot; tiny-model false positive; +0.72 pp browser drift measured late | Stage 5 gate-first against fresh real-shape `fp32`/`fp16` reference + target runtime parity before claiming numbers |
| Manual `NOTICE` erratum (`moth-50 0.9.7 → 0.9.8`, `D37`) | Wrong LM credited post-release | Stage 6 pre-publish SHA-256 asset manifest and `NOTICE` source verification checklist |
| Stale card / wrong HF push or Gradio mismatch (`moth-50`) | Checked ad-hoc in repo-specific scripts | Optional Stage 7 `verify_hf_stage.py` version-match + dry-run + private-first + static-Space COOP/COEP check |
| Broken arXiv tarball / abstract >1,920 chars (`moth-50`) | Caught late while preparing `ARXIV.md` | Optional Stage 8 `check_arxiv_bundle.py` referenced-file check, `main.pdf` exclusion, clean-dir compile check, and abstract length gate |
| Scattered docs (`moth-20`/`50`) | Decisions spread across 20+ docs and `STATUS.md` | Single `docs/lifecycle-playbook.md` and flat append-only `ledger.md` |

## 6. Skill Definitions

1. **`problem-scoping-and-budget`** — Writes `scoping-brief.md`: task definition, single text/feature normalizer invariant, primary & guardrail metrics, byte/RAM/latency ceilings, target runtime (ONNX/WASM, MLX, CoreML, CPU), packaging contract (e.g. fixed file list + SHA-256), hardware/kernel compatibility check (routing local vs Colab), and explicit non-goals.
2. **`dataset-hygiene-and-leakage`** — Defines split roles (`train`, `dev/ranking`, `veto`, `reused comparability`, `external`, `diagnostic`), enforces hard exclusion rules (no eval/NC/synthetic in restricted splits), audits licenses (no commercial-API output or voice cloning), tracks oversampling/noise mixing, and runs `scripts/leakage_audit.py` across train, eval, and auxiliary corpora (LM, retrieval, glossaries).
3. **`pre-register-gates`** — Writes and commits `protocol.md` before Run 0: pinned file/tokenizer/LM/normalizer SHA-256 hashes, primary metrics and unmatched-baseline disclosure rules, sample-size / minimum detectable effect (MDE) sanity check, seed-mean rule, paired bootstrap CI parameters (`scripts/bootstrap_ci.py`), veto gates, stop rules, and dated post-hoc amendment rules (never silently move a gate).
4. **`local-training-apple-silicon`** — Primary profile: Apple Silicon (M3/M5 Pro 16 GB unified memory), applicable to any memory-constrained local host. Enforces 200-step real-data memory/throughput probe, per-block activation checkpointing, `bf16` (or verified dtype), `caffeinate -i` + AC power on macOS, resumable atomic checkpoints (`scripts/atomic_io.py`), non-blocking logging (no device-side scalar sync deadlocks), NaN/non-finite checks, periodic collapse canary (silence/constant/majority class), and multi-seed screening when results are close or unstable. Routes CUDA-only/OOM workloads to `colab-agent-training`.
5. **`colab-agent-training`** — Remote training on Google Colab driven directly from the coding agent via **`google-colab-cli`** (`uv tool install google-colab-cli`; `colab run`, `colab exec`, `colab ssh` for reproducible one-shot jobs) or **`googlecolab/colab-mcp`** (`uvx git+https://github.com/googlecolab/colab-mcp` for interactive notebook/kernel debugging), with documented manual Colab/Kaggle fallback when CLI/MCP is unavailable. Covers: GPU selection/budget matching `scoping-brief.md`, clean code packaging via `scripts/snapshot_manifest.py` (never blind zips or secret uploads), remote environment/GPU verification + 20-step smoke test, CUDA sync-deadlock avoidance, resumable atomic checkpoints persisted before disconnect, downloading outputs + verifying SHA-256 **before** runtime teardown, and recording exact environment/archive hashes in `runs/<id>/`.
6. **`calibration-and-evaluation`** — Checks cheap decode/LM/threshold ablations before retraining. Fits post-hoc temperature scaling on held-out validation only (`scripts/ece_calibration.py`, supporting variable candidate sets), reports `accuracy`/`NLL`/`Brier`/`ECE`/`entropy`, builds risk-coverage curves (`AURC`, `E-AURC`, `act vs escalate` thresholds), and performs subgroup (per-category/per-speaker) and OOD gap analysis. Requires paired bootstrap CIs from `pre-register-gates` for checkpoint comparisons.
7. **`quantization-and-runtime-parity`** — Enforces the gate-first rule: no quantized (`int8`/`4-bit`) or exported (`ONNX`/`WASM`/`MLX`/`CoreML`) metric is valid until `scripts/compare_quant_gate.py` passes against a fresh real-shape `fp32`/`fp16` reference (never tiny synthetic models alone). Covers NaN/Inf/all-zero detection, argmax-flip inspection, bundle byte-budget check with SHA-256, profile-before-tuning discipline (fused single-pass encode, `inference_mode`, length bucketing), and platform gotchas (macOS App Nap background throttling, Metal 8-bit failures, MLX tokenizer/dtype casts, VAD/resampling browser parity).
8. **`experiment-log-and-model-card`** — Append-only experiment logging (including **negative results, rejected hypotheses, and stop rules**), flat `ledger.md` index, strict git safety reminder (never commit/push/tag without explicit approval), asset manifest SHA-256 check, `NOTICE` / third-party attribution verification prior to release, and `MODEL_CARD.md` template featuring `Honest Limits`, `Reused-Test Disclosure`, and unmatched-baseline labeling.
9. **`huggingface-model-release`** *(optional — Stage 7)* — Safe publishing of verified model packages, datasets, and optional static browser-demo Spaces to Hugging Face Hub. Enforces dry-run by default via `scripts/verify_hf_stage.py` (exact SHA-256 match against release manifest, `MODEL_CARD.md` title/version match, `NOTICE` present, byte ceiling check, no secrets/tokens), credentials strictly from env (`HF_TOKEN`) or `hf auth login`, staged `--private` upload before switching public, static Space preference over Gradio for local-first models (documenting COOP/COEP 1-thread fallback), CC-BY-NC non-redistribution check for datasets, and post-upload download/render verification. Never pushes without explicit user approval.
10. **`paper-and-arxiv-release`** *(optional — Stage 8)* — Reproducible ML technical report / preprint writing and arXiv submission packaging. Enforces the question–method–results–limitations spine (zero hype, tables-first with CIs and unmatched baselines, negative results included, every number linked to a real artifact), `CITATION.cff` and `.zenodo.json` consistency (authors, version, license, release date, URLs), and arXiv packaging via `scripts/check_arxiv_bundle.py` (only referenced files + `main.bbl`, excludes `main.pdf`, checks ASCII-only for `pdflatex` vs `tectonic`/XeTeX, checks plain-text abstract ≤ 1,920 chars, optional clean-dir recompile). Includes post-acceptance back-population checklist (add arXiv ID to `README.md`, `CITATION.cff`, and HF model card). Never submits automatically.

## 7. Python Micro-Script Contracts

All 8 scripts use **Python 3.10+ stdlib only**, accept `--help`, emit deterministic JSON (when writing reports or with `--json`), and follow a uniform exit-code contract:
- **`0`**: success / gate passed
- **`1`**: invalid arguments, schema mismatch, missing file, or ID/row-count mismatch
- **`2`**: check or gate failed (leak detected, secret matched, gate/veto failed, NaN/all-zero/tolerance/byte-budget violated)

### 7.1 `dataset-hygiene-and-leakage/scripts/leakage_audit.py`
- **Inputs:** `--corpus PATH` (JSONL or plain text), `--set LABEL=PATH` (repeatable), `--text-field` (default `text`), `--id-field` (default `id`), `--spans-field` (optional token-span field like `en_spans`), `--n` (default `4`), `--out PATH` (optional), `--fail-on-exact`, `--fail-on-ngram-share FLOAT`.
- **Normalization:** built-in deterministic lowercase + punctuation-strip + whitespace-collapse normalizer (documented in JSON output; users with custom normalizers pass pre-normalized fields or specify `--text-field`).
- **Output:** corpus SHA-256, row/word counts, per-set exact normalized matches (+ first 20 IDs), unique and occurrence-weighted word n-gram overlap (+ top 10 shared grams), and optional span/term corpus frequency buckets (`0`, `1`, `>=2`).

### 7.2 `pre-register-gates/scripts/bootstrap_ci.py`
- **Inputs:** `--mode ratio|mean`, `--ref PATH` (JSONL), `--cand PATH` (or repeatable `--cand-seed PATH` for seed-mean aggregation), `--id-field` (default `id`), `--num-field` (default `num`), `--den-field` (optional for `ratio`, default `den`), `--resamples` (default `1000`), `--seed` (default `0`), `--alpha` (default `0.05`), `--direction lower|higher`, `--min-delta FLOAT` (optional, improvement threshold in candidate vs reference units), `--veto` (fail iff 95% CI lies strictly on the worse side), `--out PATH` (optional).
- **Invariants:** requires identical ID sets across `--ref` and every `--cand`/`--cand-seed` (exit `1` on mismatch); averages per-item numerator/denominator across seeds before bootstrapping when `--cand-seed` is used (avoiding multi-seed multiple-testing inflation).
- **Output:** point estimates (per seed and mean), paired delta (`cand - ref`), percentile CI `[lo, hi]`, gate verdict, parameters, and input SHA-256 hashes.

### 7.3 `local-training-apple-silicon/scripts/atomic_io.py`
- **Library functions:** `atomic_write_bytes(path, data)`, `atomic_write_text(path, text)`, `atomic_write_json(path, obj)`, `sha256_file(path)`, `write_checkpoint_manifest(manifest_path, step, seed, files, extra=None)`, `verify_manifest_hashes(manifest_path)`.
- **Atomic guarantee:** writes to temp file in the destination directory, calls `flush()` and `os.fsync()`, replaces via `os.replace()`, then best-effort fsyncs the parent directory (cleaning up the temp file on failure).
- **CLI subcommands:** `sha256 <file>`, `verify-manifest <manifest.json>`, `write-json <dest> --input <src|->`. Exit `2` on SHA-256 mismatch or missing manifest file.

### 7.4 `colab-agent-training/scripts/snapshot_manifest.py`
- **Inputs:** `--root PATH` (default `.`), `--out PATH` (manifest JSON), `--pack PATH` (optional `.tar.gz` archive built deterministically from the exact listed files), `--exclude GLOB` (repeatable, extends defaults), `--allow-pattern GLOB` (repeatable override for reviewed false positives).
- **Default excludes:** `.git/`, `.venv/`, `venv/`, `__pycache__/`, `.pytest_cache/`, `node_modules/`, `runs/`, `checkpoints/`, `models/`, `data/raw/`, `data/shards/`, `*.pt`, `*.pth`, `*.onnx`, `*.bin`, `*.safetensors`, `*.wav`, `*.flac`.
- **Secret guard (fail-closed, exit `2`):** refuses to emit manifest/archive if any included path matches `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `id_rsa*`, `*credentials*.json`, or `*secret*` (unless overridden via `--allow-pattern`).
- **Output:** deterministic sorted file list with byte sizes and SHA-256 hashes, total bytes, git HEAD commit + dirty status (if inside a git repo), and optional archive SHA-256.

### 7.5 `calibration-and-evaluation/scripts/ece_calibration.py`
- **Inputs:** `--input PATH` (JSONL with `{"label": int, "logits": [...]}` or `{"label": int, "probs": [...]}` and optional `group` field), `--bins` (default `15`), `--fit-temperature` (1D NLL minimization via bounded coarse grid + golden-section refinement on `log_T` in `[-4.0, 4.0]`), `--temperature FLOAT` (apply externally fitted temperature; mutually exclusive with `--fit-temperature`), `--target-risk FLOAT` (optional threshold lookup), `--coverage FLOAT` (repeatable `accuracy@coverage` report), `--group-field` (optional, default `group`), `--out PATH` (optional).
- **Invariants:** handles variable-length candidate arrays per row; rejects rows with `< 2` candidates, out-of-range labels, or NaN/Inf logits (exit `1`). Prevents accidental fitting unless `--fit-temperature` is explicitly passed.
- **Output:** `n`, `temperature`, `accuracy`, `nll`, `brier`, `ece`, `mean_entropy`, `aurc`, `e_aurc`, optional `threshold_at_target_risk` and `accuracy_at_coverage`, per-bin calibration table, and optional per-group breakdown.

### 7.6 `quantization-and-runtime-parity/scripts/compare_quant_gate.py`
- **Inputs:** `--ref PATH` (JSONL), `--cand PATH` (JSONL), `--id-field` (default `id`), `--label-field` (default `label`), `--probs-field` (default `probs`, optional), `--pred-field` (default `pred`, optional when `probs` omitted), `--score-field` (optional numeric per-item metric, e.g. WER/loss, used with `--direction lower|higher`; mutually exclusive with accuracy mode), `--direction higher|lower` (default `higher`), `--max-metric-drop FLOAT` (default `0.005`), `--max-ece-delta FLOAT` (default `0.02`), `--max-flip-rate FLOAT` (optional), `--bins` (default `15`), `--bundle-dir PATH` (optional), `--max-bytes INT` (optional), `--out PATH` (optional).
- **Checks:**
  1. Exact ID-set match and non-empty inputs (exit `1` on mismatch).
  2. NaN / Inf / all-zero probability vector detection in candidate (exit `2`, catches Metal 8-bit failures).
  3. Primary metric (accuracy from `probs` argmax or `pred == label`, or mean of `--score-field`), signed improvement/drop vs `--direction`, and tolerance check against `--max-metric-drop`.
  4. Optional ECE comparison when `probs` are present.
  5. `argmax_flip_count` and `argmax_flip_rate` (when `probs` or `pred` are present, with first 20 flipped IDs).
  6. Optional bundle directory byte total vs `--max-bytes` with per-file SHA-256 manifest.
- **Output:** structured JSON pass/fail report with per-check status and exact deltas.

### 7.7 `huggingface-model-release/scripts/verify_hf_stage.py`
- **Inputs:** `--release-dir PATH`, `--manifest PATH` (JSON with `version` and `files: {name: {sha256, bytes}}`, or `config.json` with asset hash metadata), `--card PATH` (e.g. `MODEL_CARD.md`), `--version STR` (optional override if manifest omits it), `--max-bytes INT` (optional ceiling), `--require-file NAME` (repeatable; default includes `NOTICE`), `--out PATH` (optional).
- **Checks:**
  1. Every file in the manifest exists in `--release-dir` with matching byte size and SHA-256 (exit `2` on drift/missing).
  2. Required files (default `NOTICE`) exist and are non-empty (exit `2`).
  3. `MODEL_CARD.md` exists and its H1 heading/frontmatter contains the exact release `version` (prevents publishing true numbers for the wrong artifact, exit `2`).
  4. Total byte size ≤ `--max-bytes` if given (exit `2`).
  5. Secret/token scan across staged directory filenames (`.env`, `*.pem`, `*.key`, `*token*`, `*secret*`) — exit `2` if matched.
- **Output:** deterministic JSON dry-run upload plan (file list, bytes, truncated + full SHA-256, checks status). Never touches the network or reads `HF_TOKEN`.

### 7.8 `paper-and-arxiv-release/scripts/check_arxiv_bundle.py`
- **Inputs:** `--paper-dir PATH` (default `.`), `--main` (default `main.tex`), `--bbl PATH` (optional, defaults to `<paper-dir>/main.bbl`), `--extra FILE` (repeatable, e.g. `arxiv.sty`, `references.bib`), `--abstract-file PATH` (optional plain-text abstract to enforce arXiv's 1,920-char limit), `--max-abstract-chars INT` (default `1920`), `--pack PATH` (optional clean `.tar.gz` output), `--compile-check` (optional clean-dir recompile using `tectonic` or `pdflatex` if available on `PATH`), `--strict-ascii` (fail exit `2` on non-ASCII bytes in `.tex`/`.bib`), `--out PATH` (optional).
- **Checks:**
  1. Parses `\includegraphics`, `\input`, `\include`, and `\bibliography` (stripping LaTeX comments) and verifies every referenced file exists (exit `2` if missing; resolves auto-extensions such as `figures/foo` → `figures/foo.pdf`).
  2. Refuses to pack `main.pdf` or build intermediates inside the archive.
  3. Checks `main.bbl` exists when `--pack` is requested (exit `2` if missing).
  4. Reports non-ASCII characters in `.tex`/`.bib` (warning by default; exit `2` with `--strict-ascii`).
  5. Validates plain-text abstract character count ≤ `--max-abstract-chars` when `--abstract-file` is given (exit `2` if over limit).
- **Output:** structured JSON report (staged files, archive bytes/SHA-256, warnings, check results, optional compile-check result).

## 8. Installer (`install.sh`)

- POSIX `sh` script (`#!/bin/sh`, `set -eu`), zero external dependencies beyond standard Unix utilities (`cp`, `ln`, `mkdir`, `rm`, `dirname`).
- Flags:
  - `--target opencode|claude|antigravity|codex|all` (required unless `--dest` is given)
  - `--scope global|project` (default `project`)
  - `--mode symlink|copy` (default `symlink`)
  - `--skill <skill-id>` (optional; installs a single skill instead of all 10)
  - `--dest <path>` (explicit destination override, bypasses `--target`/`--scope`)
  - `--force` (replaces existing target skill directories)
  - `--dry-run` (prints planned actions without touching disk)
- Default paths will be verified against each client's current documentation during implementation (before writing `install.sh` and `README.md`). Existing non-matching directories are never overwritten without `--force`.

## 9. Verification Strategy

1. **`tests/test_skills_schema.py`** (`unittest`):
   - Every directory under `skills/` matches `^[a-z0-9]+(-[a-z0-9]+)*$`.
   - Every `SKILL.md` parses YAML frontmatter (`name`, `description`), `name == dir_name`, `description` non-empty and starts with/contains trigger guidance.
   - Body line count ≤ 100 lines.
   - Required sections present (`## When to use`, `## Workflow`, `## Stop rules`, `## Handoff`).
   - All relative Markdown links and script/template references in `SKILL.md`, `references/`, and `docs/` resolve to existing files.
   - `README.md` skill roster matches `skills/` directory set 1:1.
2. **`tests/test_scripts.py`** (`unittest`):
   - `leakage_audit.py`: clean split exit `0`, exact match exit `2`, n-gram threshold exit `2`, span frequency buckets `0/1/>=2`.
   - `bootstrap_ci.py`: ratio & mean modes, deterministic seed, ID mismatch exit `1`, seed-mean averaging, veto pass (`0`) and fail (`2`).
   - `atomic_io.py`: round-trip write/read, manifest hash pass (`0`) and tamper fail (`2`), temp cleanup on error.
   - `snapshot_manifest.py`: excludes defaults, deterministic SHA-256, `--pack` `.tar.gz` integrity, secret guard blocks `.env` / `*.pem` (exit `2`), `--allow-pattern` override works.
   - `ece_calibration.py`: variable candidate widths, overconfident logits yield lower NLL after `--fit-temperature`, separate apply mode, `AURC`/`E-AURC`, subgroup output, invalid row exit `1`.
   - `compare_quant_gate.py`: pass (`0`), ID mismatch (`1`), NaN/Inf/all-zero (`2`), metric drop > `0.005` (`2`), ECE delta > `0.02` (`2`), flip reporting, bundle byte budget pass/fail (`2`).
   - `verify_hf_stage.py`: valid stage pass (`0`), tampered SHA-256 (`2`), mismatched `MODEL_CARD.md` version (`2`), missing `NOTICE` (`2`), byte ceiling exceeded (`2`), secret filename blocked (`2`).
  - `check_arxiv_bundle.py`: referenced file resolved & clean `.tar.gz` excludes `main.pdf` (`0`), missing `\includegraphics`/`\input` target (`2`), missing `main.bbl` on `--pack` (`2`), abstract > 1,920 chars (`2`), non-ASCII warning / `--strict-ascii` (`2`).
  - `install.sh`: `sh -n install.sh` syntax check, `--dry-run` smoke tests, temp-dir copy/symlink and `--force` guard tests.

## 10. Grounding & Empirical Accuracy (`docs/case-studies.md`)

Every cited figure must come directly from the verified local sibling repos:
- `ant-4b` & `ant-08b` (`semantique-team.github.io/content/articles/building-ant-4b-and-ant-08b.md`, `ant-4b/ant/calibration/calibrator.py`, `ant-4b/ant/evaluation/metrics.py`)
- `moth-20` (formerly `moth-stt`) & `moth-50` (`semantique-team.github.io/content/articles/building-moth-and-moth-50.md`, `moth-20/AGENTS.md`, `moth-50/experiments/E-002-protocol.md`, `moth-50/tools/lm_corpus_overlap.py`, `moth-50/tools/upload_hf.py`, `moth-50/tools/publish_space.py`, `moth-50/CITATION.cff`, `moth-50/.zenodo.json`, `moth-50/paper/ARXIV.md`, `moth-50/paper/make_arxiv_bundle.py`)
- `factory` (`semantique-team.github.io/factory/AGENTS.md`, `factory/skills/experiment-log/SKILL.md`, `factory/skills/paper-writing/SKILL.md`)
- Google Colab agent tooling: `google-colab-cli` and `googlecolab/colab-mcp` (verified via public references; exact CLI flags to be checked before writing `references/colab-cli-and-mcp.md`).

Note in `README.md` and `docs/case-studies.md` that `moth-stt` was renamed to `moth-20` on GitHub.

## 11. Spec Self-Review Checklist

- No `TBD`/`TODO` placeholders or open ambiguities remain.
- One internal detail explicitly scheduled for verification during implementation (client default skill directories in `install.sh` and exact `google-colab-cli` / `colab-mcp` command flags in `references/colab-cli-and-mcp.md`) so zero paths or flags are guessed.
- Scope is cohesive and buildable in one structured implementation plan (repo bootstrap → 8 micro-scripts + tests → 10 skills + references/templates → `docs/lifecycle-playbook.md` + `docs/case-studies.md` → `install.sh` + `README.md`/`AGENTS.md`/`LICENSE` → schema/unit verification).
