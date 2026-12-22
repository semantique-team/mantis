---
name: pre-register-gates
description: Use before launching any training, fine-tuning, decoder grid, or ablation run to freeze splits, hashes, statistical power checks, seed-mean rules, bootstrap CIs, veto gates, and stop rules.
---

Freeze the experiment rules *before* any candidate score exists so outcomes stay honest.

## When to use

- Before Run 0 of a new model and before every candidate recipe, LM, decoder, or architecture comparison.
- Whenever writing a dated post-hoc amendment after discovering an underpowered or flawed clause.
- Not for ad-hoc smoke tests that will never be cited in comparisons (still label them `smoke-only`).

## Workflow

1. Copy [templates/protocol.md](templates/protocol.md) to `docs/protocols/<id>-protocol.md` (or `experiments/<id>-protocol.md`) and commit it **before** running the experiment.
2. Pin every comparable invariant with SHA-256 hashes: dataset manifests, tokenizer/vocab, auxiliary LM/index, normalizer version, and frozen decoder/inference settings.
3. Run a **sample-size / MDE (minimum detectable effect) sanity check**:
   - Count the actual reference items/words/terms in each gated slice.
   - Verify the threshold is larger than noise (do not gate a 144-word slice at 0.5 pp = 0.72 words). Make low-power slices `report-only`.
4. Define the **seed statistic** before launching:
   - Screening: 1 seed allowed; gaps smaller than ~1 pp or within CI are **not** wins.
   - Promotion / final recipe: ≥ 2 seeds evaluated via **per-item seed mean** (never "both seeds must pass separate one-sided tests", which inflates false fails).
5. Declare **unmatched baselines** explicitly (larger models scored on the same manifest/normalizer/metric are context, not an apples-to-apples leaderboard).
6. Pre-register the **veto gate** and **stop rule** (what outcome adopts, rejects, triggers a second seed, or closes the model line).
7. After runs finish, evaluate using [scripts/bootstrap_ci.py](scripts/bootstrap_ci.py):
   ```sh
   python3 scripts/bootstrap_ci.py \
     --mode ratio --direction lower --veto \
     --ref runs/base/dev.jsonl \
     --cand-seed runs/cand/s0.jsonl --cand-seed runs/cand/s1.jsonl \
     --resamples 1000 --seed 0 --out runs/cand/gate.json
   ```
8. If a clause must change after reading results, follow [references/protocol-amendments.md](references/protocol-amendments.md) — add a dated **post-hoc** amendment and re-score affected baselines under both definitions.

## Stop rules

- Stop if candidate and reference differ in split, row count, normalizer, or auxiliary LM without `--allow-other` disclosure (not comparable — do not compute delta).
- Stop if a gate clause requires sub-1-item resolution; move it to `report-only` *before* reading the result.
- Stop and close the model line cleanly if the pre-registered stop rule triggers; do not keep fishing on the test set.

## Handoff

- **Requires:** `docs/scoping-brief.md`, validated manifests, `data/sources.lock.json`, and `leakage_audit.json`.
- **Produces:** frozen `protocol.md` (committed before Run 0) and later `gate.json` CI reports.
- **Next:** `local-training-apple-silicon` (Stage 3a) or `colab-agent-training` (Stage 3b), per `scoping-brief.md`.
- **On failure:** keep the incumbent baseline, record the negative result in `experiment-log-and-model-card`, and follow the protocol's next-step mapping.
