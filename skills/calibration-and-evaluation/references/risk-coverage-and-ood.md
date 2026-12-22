# Calibration, Risk–Coverage, and OOD Escalation

## 1. Decode / LM Fixes First (Zero Weight Changes)

Before launching a multi-hour retrain, check whether inference-side parameters are leaving points on the table:

- **`moth-20` `E-022`:** recalibrating `lm_weight` and `token_bonus` on unchanged acoustic weights recovered **6.85 WER pp on T-600** (`32.77% → 25.92%`) and **8.77 WER pp on T-S3** (`35.43% → 26.66%`).
- **`moth-20` `0.8.1` (`E-031`):** rebuilding only the 5.4 MB trigram LM (with `model.int8.onnx` byte-identical to `0.8.0`) raised rare-term aligned ETA from **28.4% → 46.9%**, while documenting the natural-term trade-off (`432/817` vs gate `>= 431`).
- **Counter-example (`moth-50` `E-009`):** a 20-point dev-macro decoder grid won dev-macro by 0.06 pp but regressed `S1-dev` (+0.58 pp WER, −1.12 pp ETA) and was correctly vetoed.

## 2. Temperature Scaling for Variable Candidate Sets

Adapted directly from `ant-4b/ant/calibration/calibrator.py`:

- A single scalar temperature `T > 0` (`p = softmax(z / T)`) fitted by NLL minimization on a held-out validation split is well-defined even when candidate count `N` varies per example (2 to 100+), and preserves permutation invariance and top-1 ranking.
- A constant bias cancels inside softmax, so prefer scalar `T` over richer post-hoc calibrators unless held-out validation proves lower NLL and ECE without hurting OOD.
- Never fit `T` on the test split or on the training split (where logits are memorized and overconfident).

## 3. Act vs Escalate (Risk–Coverage Policy)

Adapted from `ant-4b/ant/evaluation/metrics.py`:

- Sort predictions descending by max probability (confidence).
- At coverage `c` (fraction of examples acted on automatically), **risk** is the error rate among the acted-on subset.
- **AURC** = mean risk across all coverage points (lower is better).
- **E-AURC** = `AURC - oracle_AURC` (excess risk over perfect confidence ranking).
- Choose the escalation threshold on validation to meet a product `target_risk`, then report realized risk and coverage on test and **separately** on OOD.

## 4. Real OOD & Subgroup Evidence (`ant-4b` / `ant-08b`)

On the 648-row test split vs 456-row OOD split:

| Model | Test acc / ECE | OOD acc / ECE |
| --- | --- | --- |
| ANT-4B | `0.739` / `0.0555` | `0.597` / `0.123` |
| ANT-08B | `0.674` / `0.0609` | `0.570` / `0.220` |

Aggregate accuracy hides failure modes: ANT-08B matched 4B on several routing tasks but collapsed on fine semantic discrimination (`bug_component` `0.33` vs `0.70`, `candidate_screening` `0.47` vs `0.69`), while `transaction_risk` sat near chance for both (8 test rows) — signaling a **data** problem, not a parameter-count problem.

Similarly, MOTH-50's T-600 breakdown exposed where error grows (`italianized` `3.75%` WER / `96.25%` ETA vs multi-word `phrase` `18.86%` WER / `60.28%` ETA), and S3 (untrained voice) checked voice memorization (`13.37%` vs S2 `13.47%` and S1 `10.06%`).
