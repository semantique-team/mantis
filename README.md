<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-white.png">
  <img src="docs/assets/logo.png" alt="MANTIS icon" width="96" height="96">
</picture>

# MANTIS

> Open-source agent skills for scoping, training, calibrating, evaluating, quantizing, and releasing **small local AI models** with a reproducible, gate-first workflow.

Compatible with **OpenCode**, **Claude Code**, **Antigravity**, and **Codex** via the Agent Skills standard (`skills/<skill-id>/SKILL.md`). Zero third-party runtime dependencies: every helper script uses Python 3.10+ stdlib only, with both POSIX `install.sh` (macOS/Linux/WSL/Git Bash) and PowerShell `install.ps1` (native Windows).

- **Organization:** [Semantique](https://github.com/semantique-team)
- **License:** [Apache-2.0](LICENSE)
- **End-to-end guide:** [docs/lifecycle-playbook.md](docs/lifecycle-playbook.md)
- **Evidence map:** [docs/case-studies.md](docs/case-studies.md)
- **Changelog:** [CHANGELOG.md](CHANGELOG.md)

---

## Why MANTIS

When coding agents help build small local models, the same silent failures keep repeating:

- **Unchecked data leakage** between train, eval, and auxiliary corpora (LM text, retrieval pools, glossaries).
- **Drifting comparisons** across runs evaluated on different splits, row counts, normalizers, or seeds.
- **Underpowered gates and single-seed traps** mistaken for real gains or regressions.
- **Uncalibrated confidence** (missing temperature scaling, ECE, and *act vs escalate* thresholds).
- **Unverified quantization and runtime parity** (reporting `fp32` Python numbers when the product runs `int8` on ONNX/WASM or MLX).
- **CUDA-only kernels and OOM crashes** on memory-constrained local hardware (e.g. 16 GB Apple Silicon or WDDM-shared Windows GPUs).
- **Forgotten negative results** and model cards written like marketing copy instead of honest limits.

MANTIS turns verified lessons from Semantique's **ANT** (`ant-4b`, `ant-08b`) and **Moth** (`moth-20`, formerly `moth-stt`; `moth-50`) projects into focused skills with blocking gates, templates, and standalone Python stdlib checkers.

---

## Lifecycle Flow

Stages **0–6** are the **core engineering workflow** and stand alone for internal or local models. Stages **7–8** are **explicitly optional** — skip Hugging Face publishing if you distribute elsewhere, and skip Stage 8 if you are not writing a paper or arXiv preprint. See [docs/lifecycle-playbook.md](docs/lifecycle-playbook.md) for the full kickoff checklist and failure-routing table.

```text
0. problem-scoping-and-budget        -> scoping-brief.md (budget, normalizer, kernel check)
1. dataset-hygiene-and-leakage       -> split roles, licenses, leakage_audit.json
2. pre-register-gates                -> protocol.md (hashes, MDE, seed-mean, stop rule)
3. Training (explicit fork)
   ├─ local-training-apple-silicon   -> 200-step probe, resumable atomic checkpoints
   └─ colab-agent-training           -> snapshot manifest, Colab CLI/MCP run, pull & teardown
4. calibration-and-evaluation        -> temp scaling, ECE, risk/coverage, subgroup & OOD
5. quantization-and-runtime-parity   -> fresh fp32/fp16 ref gate, runtime parity, byte check
6. experiment-log-and-model-card     -> ledger row, negative results, NOTICE, MODEL_CARD.md
   ── core lifecycle complete ──
7. huggingface-model-release   [OPT] -> dry-run verified HF Model / Dataset / static Space
8. paper-and-arxiv-release     [OPT] -> preprint, CITATION.cff, Zenodo metadata, arXiv tarball
```

---

## Skills Roster

| Stage | Skill | Status | Script (stdlib) | Purpose |
| --- | --- | --- | --- | --- |
| 0 | `problem-scoping-and-budget` | Core | — | Lock task, single normalizer, byte/latency ceilings, packaging contract, and kernel/runtime viability before coding. |
| 1 | `dataset-hygiene-and-leakage` | Core | `scripts/leakage_audit.py` | Define split roles, enforce licenses, and audit exact, n-gram, and span overlap across train, eval, and auxiliary corpora. |
| 2 | `pre-register-gates` | Core | `scripts/bootstrap_ci.py` | Freeze hashes, sample-size/MDE checks, seed-mean statistics, paired bootstrap CIs, veto gates, and stop rules before Run 0. |
| 3a | `local-training-apple-silicon` | Core | `scripts/atomic_io.py` | Run memory-probed, checkpointed, resumable atomic training on Apple Silicon, Windows (CUDA/DirectML/WSL2), or constrained local hosts with collapse canaries. |
| 3b | `colab-agent-training` | Core | `scripts/snapshot_manifest.py` | Drive Google Colab GPUs from a coding agent (`google-colab-cli` or `colab-mcp`) with secret-safe snapshots and verified teardown. |
| 4 | `calibration-and-evaluation` | Core | `scripts/ece_calibration.py` | Check cheap decode/LM ablations first; fit temperature scaling on val; report ECE/NLL/Brier, risk/coverage, subgroups, and OOD. |
| 5 | `quantization-and-runtime-parity` | Core | `scripts/compare_quant_gate.py` | Gate `int8`/`4-bit`/export builds against fresh real-shape `fp32`/`fp16` references, check NaN/zero/flips, parity, and byte ceilings. |
| 6 | `experiment-log-and-model-card` | Core | — | Record append-only experiment entries (including negative results), flat `ledger.md`, SHA-256 manifests, `NOTICE`, and `MODEL_CARD.md`. |
| 7 | `huggingface-model-release` | Optional | `scripts/verify_hf_stage.py` | Stage and dry-run verify HF Model/Dataset/static Space uploads (version match, SHA-256, `NOTICE`, no secrets, private-first). |
| 8 | `paper-and-arxiv-release` | Optional | `scripts/check_arxiv_bundle.py` | Write artifact-grounded ML preprints, align `CITATION.cff`/`.zenodo.json`, and build verified arXiv source tarballs (≤1,920-char abstract). |

Each skill is self-contained: copying a single `skills/<skill-id>/` directory into another repository leaves its instructions, references, templates, and script fully functional.

---

## Install

Clone MANTIS and run `install.sh` from your target project (for `--scope project`) or anywhere (for `--scope global`):

```sh
git clone https://github.com/semantique-team/mantis.git
cd /path/to/your-ml-project

# Preview first (no files touched)
/path/to/mantis/install.sh --target opencode --dry-run

# Install all 10 skills via symlink into your project
/path/to/mantis/install.sh --target opencode        # .opencode/skills/
/path/to/mantis/install.sh --target claude          # .claude/skills/
/path/to/mantis/install.sh --target antigravity     # .agents/skills/
/path/to/mantis/install.sh --target codex           # .agents/skills/
/path/to/mantis/install.sh --target all             # deduplicated

# Global install, copy mode, or single skill
/path/to/mantis/install.sh --target opencode --scope global
/path/to/mantis/install.sh --target claude --mode copy --skill pre-register-gates
/path/to/mantis/install.sh --dest ./custom/skills --mode copy
```

Default paths (macOS/Linux; on Windows use `%USERPROFILE%` and backslashes):

| Client | Project scope | Global scope |
| --- | --- | --- |
| OpenCode | `.opencode/skills` | `~/.config/opencode/skills` |
| Claude Code | `.claude/skills` | `~/.claude/skills` |
| Antigravity | `.agents/skills` | `~/.gemini/config/skills` |
| Codex | `.agents/skills` | `~/.agents/skills` |

Existing target directories are skipped unless `--force` is passed.

### Windows (PowerShell)

Use `install.ps1` on native Windows (PowerShell 5.1+ or 7+; defaults to `-Mode copy` because symlinks require Developer Mode or an elevated shell):

```powershell
# Preview first (no files touched)
C:\path\to\mantis\install.ps1 -Target opencode -DryRun

# Install all 10 skills into your project
C:\path\to\mantis\install.ps1 -Target all

# Global install, symlink mode, or single skill
C:\path\to\mantis\install.ps1 -Target claude -Scope global -Skill pre-register-gates -Force
```

Or run `install.sh` directly inside Git Bash or WSL2.

---

## Relationship to `semantique-team/factory`

`semantique-team/factory` is Semantique's internal repo for brand design (`brand-identity`), research journals (`research-journal`), generic writing (`paper-writing`), and agents (`frontend`, `the-thinker`). MANTIS is standalone and open-source with zero dependency on `factory`.

---

## Verify

```sh
python3 -m unittest discover -s tests -v
sh -n install.sh
```

---

## Grounding Sources

- [ANT-4B](https://github.com/semantique-team/ant-4b) and [ANT-08B](https://github.com/semantique-team/ant-08b)
- [Moth-20](https://github.com/semantique-team/moth-20) *(formerly `moth-stt`)* and [MOTH-50](https://github.com/semantique-team/moth-50)
- [moth-cs dataset](https://huggingface.co/datasets/semantique-team/moth-cs)
- [google-colab-cli](https://github.com/googlecolab/colab-cli) and [colab-mcp](https://github.com/googlecolab/colab-mcp) *(Stage 3b tooling — check upstream README for latest flags)*
