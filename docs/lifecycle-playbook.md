# MANTIS Lifecycle Playbook — New Model From Zero

The end-to-end guide for managing all 10 MANTIS skills when building a new small local AI model.

- **Stages 0–6 (Core):** required engineering workflow — sufficient on its own for internal, embedded, or product models.
- **Stages 7–8 (Optional):** publishing stages. **Skip Stage 7** if you are not releasing on Hugging Face Hub. **Skip Stage 8** if you are not writing a paper or arXiv preprint — most models stop at Stage 6 or Stage 7. Stage 8 is also independent of Stage 7 (it can cite a git release or Zenodo archive instead).

---

## 1. End-to-End Stage Map

```text
Stage 0  problem-scoping-and-budget        [CORE]
         └─ Produces: docs/scoping-brief.md (normalizer, byte/RAM/latency ceilings, kernel verdict)
         └─ Gate: hardware/runtime viable & packaging contract fixed
            │
            ▼
Stage 1  dataset-hygiene-and-leakage       [CORE]
         └─ Produces: split manifests, data/sources.lock.json, leakage_audit.json
         └─ Gate: 0 exact leaks across train/eval/auxiliary corpora; permissive licenses
            │
            ▼
Stage 2  pre-register-gates                [CORE]
         └─ Produces: protocol.md (committed BEFORE Run 0)
         └─ Gate: SHA-256 hashes pinned, MDE/power check passed, seed-mean & stop rule frozen
            │
            ▼
Stage 3  Training (explicit fork)          [CORE]
         ├─ 3a. local-training-apple-silicon  -> 200-step probe -> resumable atomic run + canary
         └─ 3b. colab-agent-training          -> snapshot_manifest -> Colab CLI/MCP run -> pull & teardown
         └─ Gate: verified resumable checkpoint hashes, zero NaN/collapse, confirmed teardown (3b)
            │
            ▼
Stage 4  calibration-and-evaluation        [CORE]
         └─ Produces: cal_val/test/ood.json, subgroup report, bootstrap CI gate.json
         └─ Gate: cheap decode/LM/calibration checked first; paired CI vs incumbent on frozen splits
            │
            ▼
Stage 5  quantization-and-runtime-parity   [CORE]
         └─ Produces: quant_gate.json, runtime parity/throughput report, verified release bundle
         └─ Gate: fresh real-shape fp32/fp16 ref, 0 NaN/zero, tolerances met, bytes <= ceiling
            │
            ▼
Stage 6  experiment-log-and-model-card     [CORE]
         └─ Produces: experiment entry, ledger.md row, SHA-256 manifest, NOTICE, MODEL_CARD.md
         └─ Core lifecycle complete (loop to 1–5 for next hypothesis, or archive on stop rule)
            │
            ▼ (optional — skip if not publishing to Hugging Face Hub)
Stage 7  huggingface-model-release         [OPTIONAL]
         └─ Produces: hf-dry-run.json, private-staged then public Model / Dataset / static Space
         └─ Gate: SHA-256 & version match, NOTICE present, no secrets, explicit approval before push
            │
            ▼ (optional — skip if not writing a paper or preprint)
Stage 8  paper-and-arxiv-release           [OPTIONAL]
         └─ Produces: preprint source, CITATION.cff, .zenodo.json, ARXIV.md, arxiv-bundle.tar.gz
         └─ Gate: artifact-grounded tables, ASCII/pdflatex check, <=1,920-char abstract, owner review
```

---

## 2. Which Stages Should I Run?

| Project type | Stages to run |
| --- | --- |
| Quick prototype / internal tool | `0 → 1 → 2 → 3 → 4 → 5 → 6` |
| Open-source weights / browser demo (no paper) | `0 → 1 → 2 → 3 → 4 → 5 → 6 → 7` |
| Research model + preprint (no HF Hub) | `0 → 1 → 2 → 3 → 4 → 5 → 6 → 8` |
| Full open-science release (weights + demo + paper) | `0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8` |

---

## 3. New Model Kickoff Checklist

Copy into your new repository's `STATUS.md` or kickoff issue:

```markdown
- [ ] Stage 0 (`problem-scoping-and-budget`): `docs/scoping-brief.md` frozen (normalizer, ceilings, kernel check, `training_host`)
- [ ] Stage 1 (`dataset-hygiene-and-leakage`): `data/sources.lock.json` written, licenses verified, `leakage_audit.json` passed (exit 0)
- [ ] Stage 2 (`pre-register-gates`): `protocol.md` committed BEFORE Run 0 (hashes, MDE check, seed policy, veto & stop rule)
- [ ] Stage 3 (`local-training-apple-silicon` or `colab-agent-training`):
  - [ ] local: 200-step probe logged, checkpointing enabled, keep-awake active (`caffeinate -i` on macOS; AC sleep disabled / `SetThreadExecutionState` on Windows), collapse canary active
  - [ ] colab: `snapshot_manifest.py` clean (exit 0), 20-step smoke ok, pull + SHA-256 verified before teardown
- [ ] Stage 4 (`calibration-and-evaluation`): decode/LM/temp check done; `T` fitted on val only; test/OOD & subgroup report + `bootstrap_ci.py`
- [ ] Stage 5 (`quantization-and-runtime-parity`): `compare_quant_gate.py` passed against fresh real-shape `fp32`/`fp16` ref; target runtime parity measured
- [ ] Stage 6 (`experiment-log-and-model-card`): experiment entry + `ledger.md` row (negatives included), `NOTICE` audited, `MODEL_CARD.md` version-matched
- [ ] Stage 7 [OPTIONAL] (`huggingface-model-release`): `verify_hf_stage.py` passed, explicit approval, `--private` first, post-upload SHA-256 verified
- [ ] Stage 8 [OPTIONAL] (`paper-and-arxiv-release`): `CITATION.cff` synced, `check_arxiv_bundle.py` passed (`--strict-ascii --compile-check`), owner submits & back-populates ID
```

---

## 4. Recommended Repo Skeleton for a New Model

```text
my-model/
├── docs/
│   ├── scoping-brief.md
│   ├── protocols/E-001-protocol.md
│   ├── experiments/
│   └── metrics/ledger.md
├── data/
│   ├── sources.lock.json          # Pinned revisions, URLs, SHA-256, licenses
│   └── manifests/                 # Split manifests (raw media gitignored)
├── runs/
│   └── E-001/                     # Committed: configs, logs, JSON reports (never checkpoints)
├── release/                       # Built artifact bundle + config.json + NOTICE (binaries gitignored)
├── MODEL_CARD.md
├── NOTICE
├── CITATION.cff                   # Optional (Stage 8)
└── paper/                         # Optional (Stage 8)
```

---

## 5. Failure-Routing Table

When a check fails, jump to the exact stage instead of improvising:

| Failure / signal | Action | Return to |
| --- | --- | --- |
| Local backbone has CUDA/Triton-only kernels (or missing Win32 wheels without WSL2) or fails memory probe | Switch `training_host` to `colab` (or WSL2 on capable NVIDIA hosts) | Stage 3b (`colab-agent-training`) |
| `leakage_audit.py` exits `2` (exact or high n-gram overlap) | Quarantine leaking source, rebuild derived corpus/LM/tokenizer, withdraw contaminated metrics | Stage 1 → Stage 2 |
| Gate slice has `N * threshold < 3` discrete items | Downgrade slice to `report-only` (or record larger split) before running | Stage 2 |
| `snapshot_manifest.py` exits `2` (secret match) | Exclude or remove secret file; never bypass blindly | Stage 3b |
| Non-finite loss / NaN gradient / corrupted checkpoint | Abort run, resume from last `verify-manifest` clean checkpoint, debug precision/LR | Stage 3a / 3b |
| Silence / constant-class collapse canary fires | Stop run, diagnose with ≥ 2–4 seeds before blaming architecture | Stage 3a / 3b |
| Small gap (`< 1 pp` or CI spans 0) | Do not declare a win; run a second seed (use seed-mean) or check decode/LM first | Stage 2 / Stage 4 |
| `compare_quant_gate.py` exits `2` (NaN/zero/flip/drop/bytes) | Keep quantized build OFF; ship unquantized ref if within ceiling or change backend | Stage 5 (or Stage 0) |
| Browser/WASM parity drifts or 1-thread RTFx misses target | Isolate VAD/resampling/decoder drift; verify non-isolated 1-thread & foreground tab | Stage 5 |
| `NOTICE` credits wrong component/LM | Fix `NOTICE`, bump release metadata/erratum, re-verify manifest | Stage 6 |
| `verify_hf_stage.py` exits `2` | Rebuild release bundle or update `MODEL_CARD.md` version; do not push | Stage 6 → Stage 7 |
| `check_arxiv_bundle.py` exits `2` | Fix missing file, generate `main.bbl`, strip non-ASCII, trim abstract ≤ 1,920 chars | Stage 8 |
| Pre-registered stop rule triggers | Stop fishing on test sets; log negative result honestly and archive the model line | Stage 6 (archive) |

---

## 6. Compute-Proportionality Rule

Match rigor to decision stakes:

- **Fast screening:** 1 seed is acceptable when probing hypotheses cheaply, **provided** you never claim sub-1 pp differences or CI-overlapping deltas as wins.
- **Promotion / final recipe / collapse diagnosis:** run ≥ 2 seeds (4 for unstable failure modes) and decide on the **per-item seed mean** via `pre-register-gates/scripts/bootstrap_ci.py`.
- **Single-laptop budgets:** check decode/LM/calibration ablations (Stage 4) before scheduling multi-hour retrains (Stage 3).
