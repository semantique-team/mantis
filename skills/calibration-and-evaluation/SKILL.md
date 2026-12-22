---
name: calibration-and-evaluation
description: Use after training a checkpoint to check cheap decode/LM ablations before retraining, fit post-hoc temperature scaling, compute ECE/NLL/Brier and risk-coverage policies, and analyze subgroups and OOD gaps.
---

Measure honest model quality, calibration, and escalation behavior — and test zero-retrain fixes before spending more compute.

## When to use

- Stage 4 immediately after a training run finishes and before exporting or claiming quality gains.
- Whenever evaluating a classification/decision head with probabilities or tuning a decoder/LM/threshold.
- Not for comparing quantized or browser-exported builds (use `quantization-and-runtime-parity`).

## Workflow

1. Confirm you are scoring on the **frozen splits, normalizer, and hashes** declared in `protocol.md`.
2. **Test cheap no-retrain ablations first** (weights unchanged):
   - Sequence/STT: check decoder weights (`lm_weight`, `token_bonus`, beam) or auxiliary LM rebuilds on `dev/ranking` only — veto on the veto set.
   - Decision/classification: check prompt/candidate templates and post-hoc calibration before assuming new weights are needed.
3. Fit **temperature scaling on validation ONLY** (never on test or OOD) using [scripts/ece_calibration.py](scripts/ece_calibration.py):
   ```sh
   python3 scripts/ece_calibration.py \
     --input runs/<id>/val_logits.jsonl --fit-temperature \
     --out runs/<id>/cal_val.json
   ```
   Then apply that fitted scalar `T` to held-out test and OOD splits separately:
   ```sh
   python3 scripts/ece_calibration.py \
     --input runs/<id>/test_logits.jsonl --temperature <T> \
     --target-risk 0.15 --coverage 0.5 --coverage 0.8 \
     --group-field use_case --out runs/<id>/cal_test.json
   ```
4. Report `accuracy`, `NLL`, `Brier`, `ECE` (15 equal-width bins), `mean_entropy`, `AURC`, `E-AURC`, and per-group metrics side by side — see [references/risk-coverage-and-ood.md](references/risk-coverage-and-ood.md).
5. Always report **in-distribution vs OOD calibration gap** (and per-speaker / per-category worst slices) rather than a single aggregate number.
6. Compare against the control using `pre-register-gates/scripts/bootstrap_ci.py` (same split, same IDs, seed-mean when multi-seed). Label any larger reference model **unmatched**.

## Stop rules

- Stop if temperature scaling or thresholds were fitted on test or OOD data — refit on validation only.
- Stop if aggregate score looks strong only because a low-count or easy slice hides a broken core slice (e.g. near-chance `transaction_risk` or weak `control_en`).
- Stop before retraining if a decoder, LM, or calibration bug explains the error gap.

## Handoff

- **Requires:** trained checkpoint + predictions/logits on frozen validation, veto, test, and OOD splits; frozen `protocol.md`.
- **Produces:** `cal_val.json`, `cal_test.json` (and `cal_ood.json`), fitted `T` + escalation threshold, subgroup breakdown, and bootstrap CI comparison.
- **Next:** `quantization-and-runtime-parity` (Stage 5).
- **On failure:** run targeted decode/LM/data iteration (Stage 1/2/3), or record the negative result in `experiment-log-and-model-card`.
