---
name: experiment-log-and-model-card
description: Use whenever an experiment finishes (including negative results or stop rules), when assembling a release asset manifest and NOTICE file, or when authoring/updating MODEL_CARD.md with honest limits.
---

Record every real result — positive, tied, negative, or aborted — and ship a verified, honest `MODEL_CARD.md` with accurate attributions.

## When to use

- Stage 6 after every completed or abandoned experiment, and before any release or archive freeze.
- Self-contained ML experiment record (no dependency on external internal repos).
- For Hugging Face uploading use optional Stage 7 (`huggingface-model-release`); for arXiv papers use optional Stage 8 (`paper-and-arxiv-release`).

## Workflow

1. Gather numbers strictly from **real saved artifacts** (`metrics.json`, `gate.json`, `quant_gate.json`, eval logs). Never round silently, estimate, or invent missing values (write `TODO(missing run)` explicitly).
2. Create an experiment record from [templates/experiment-entry.md](templates/experiment-entry.md) at `docs/experiments/<YYYY-MM-DD>-<slug>.md` (or follow the repo's `runs/<id>/RESULT.md` layout). Include:
   - One-sentence question, exact code/config/data/hash deltas, and verdict (`helped` / `neutral` / `hurt` / `aborted`).
   - Full comparison table including regressions at equal visibility as gains.
   - **Negative results and rejected hypotheses** — never delete failed arms or silent-collapse runs.
3. Append one row (newest first) to `docs/metrics/ledger.md` using [templates/ledger.md](templates/ledger.md).
4. **Before freezing a release**, build and verify the release manifest (SHA-256 + byte count for every required file) and audit `NOTICE` attributions using [references/notice-and-honest-limits.md](references/notice-and-honest-limits.md).
5. Write or update `MODEL_CARD.md` from [templates/MODEL_CARD.md](templates/MODEL_CARD.md) with:
   - Exact **version string** matching the release `config.json`/manifest.
   - **Reused-test disclosure** (never call repeatedly read sets "untouched final tests") and **unmatched-baseline** labels.
   - Concrete **Honest Limits** (domain, speaker/entity count, language gaps, formatting limits, max length, noise/hallucination modes, seed count).
6. **Git safety:** show `git status` / `git diff` and wait for explicit user approval before committing, tagging, or pushing.

## Stop rules

- Stop if any figure lacks a traceable source artifact path.
- Stop if `NOTICE` credits the wrong upstream component/LM or omits a required MIT/CC-BY notice.
- Stop if a model card claims "generalization" beyond the measured speaker, domain, language, or seed boundary.

## Handoff

- **Requires:** Stage 4/5 outputs (`cal_*.json`, `bootstrap_ci.py` gate report, `quant_gate.json`) and third-party asset provenance.
- **Produces:** append-only experiment entry, updated `ledger.md`, verified asset manifest + `NOTICE`, and version-matched `MODEL_CARD.md`.
- **Next:** *(core lifecycle complete)* loop to Stages 1–5 for the next hypothesis, archive on stop rule, or continue to optional `huggingface-model-release` (Stage 7) / `paper-and-arxiv-release` (Stage 8).
- **On failure:** keep previous release frozen; record dated erratum note rather than silently editing historical numbers.
