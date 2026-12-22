# Changelog

All notable changes to MANTIS are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-22

Initial public preview release for field testing on real local AI model projects.

### Added

- **10 self-contained Agent Skills** (`skills/<skill-id>/SKILL.md`, compatible with OpenCode, Claude Code, Antigravity, and Codex; every `SKILL.md` body ≤ 100 lines):
  - **Core stages (0–6):**
    - `problem-scoping-and-budget` (Stage 0) with `templates/scoping-brief.md` and `references/runtime-and-kernel-checks.md`
    - `dataset-hygiene-and-leakage` (Stage 1) with `references/split-and-license-checklist.md`
    - `pre-register-gates` (Stage 2) with `templates/protocol.md` and `references/protocol-amendments.md`
    - `local-training-apple-silicon` (Stage 3a) with `references/apple-silicon-and-profiles.md`
    - `colab-agent-training` (Stage 3b) with `references/colab-cli-and-mcp.md` covering `google-colab-cli`, `googlecolab/colab-mcp`, and manual Colab/Kaggle fallback
    - `calibration-and-evaluation` (Stage 4) with `references/risk-coverage-and-ood.md`
    - `quantization-and-runtime-parity` (Stage 5) with `references/parity-and-browser-gotchas.md`
    - `experiment-log-and-model-card` (Stage 6) with `templates/experiment-entry.md`, `templates/ledger.md`, `templates/MODEL_CARD.md`, and `references/notice-and-honest-limits.md`
  - **Optional publishing stages (7–8):**
    - `huggingface-model-release` (Stage 7, optional) with `references/hf-hub-and-static-spaces.md`
    - `paper-and-arxiv-release` (Stage 8, optional) with `templates/ARXIV.md`, `templates/CITATION.cff`, and `references/paper-voice-and-arxiv-checklist.md`
- **8 standalone Python 3.10+ stdlib micro-scripts** (zero third-party dependencies, no cross-skill imports, consistent exit codes `0`/`1`/`2`):
  - `leakage_audit.py` — exact, word n-gram, and optional span overlap auditing
  - `bootstrap_ci.py` — paired bootstrap CIs for ratio/mean metrics with per-item seed-mean and veto/min-delta gates
  - `atomic_io.py` — crash-safe atomic writes (`fsync` + `os.replace`) and checkpoint manifest SHA-256 verification
  - `snapshot_manifest.py` — deterministic SHA-256 code snapshot manifests/tarballs with fail-closed secret guard
  - `ece_calibration.py` — variable-candidate temperature scaling, ECE/NLL/Brier/entropy, risk–coverage (`AURC`/`E-AURC`), and subgroup breakdown
  - `compare_quant_gate.py` — fresh-reference quantization/runtime gate with NaN/Inf/all-zero detection, argmax flips, and bundle byte ceilings
  - `verify_hf_stage.py` — offline dry-run Hugging Face stage verifier (hashes, `NOTICE`, card version match, secret scan, byte ceiling)
  - `check_arxiv_bundle.py` — arXiv LaTeX reference checker, `main.pdf` exclusion, `main.bbl` requirement, ASCII check, ≤ 1,920-char abstract cap, and optional clean-dir recompile
- **End-to-end documentation:**
  - `docs/lifecycle-playbook.md` (Stage 0–6 core + optional Stages 7–8, kickoff checklist, failure-routing table, compute-proportionality rule)
  - `docs/case-studies.md` (verified evidence map from `ant-4b`, `ant-08b`, `moth-20`, `moth-50`, and `semantique-team/factory`, plus improvements introduced in MANTIS)
  - `docs/superpowers/specs/2026-12-22-mantis-v1-design.md`
- **Multi-agent installer (`install.sh`):** POSIX `sh` with `--target opencode|claude|antigravity|codex|all`, `--scope project|global`, `--mode symlink|copy`, `--skill`, `--dest`, `--force`, and `--dry-run`.
- **Verification suite (`tests/`):** 15 stdlib `unittest` checks covering skill schema, length budgets, relative links, README roster sync, all 8 micro-scripts, and `install.sh`.
- **License & contributor docs:** `LICENSE` (Apache-2.0), `README.md`, `AGENTS.md`, `.gitignore`.
