# Protocol Amendments, Seed-Mean Rules, and Power Checks

## 1. Never Silently Move a Gate

When a protocol flaw appears after scores exist, write a dated **post-hoc amendment** rather than editing the original rule in place:

1. Label it explicitly: **`Amendment <YYYY-MM-DD> — post-hoc (results already read)`**.
2. State **what failed** with exact numbers and CI bounds.
3. Explain **why** the clause changed using reasons independent of the result's direction (e.g. slice power, internal contradiction between sections, seed spread).
4. Record the **residual risk** honestly (including unfavorable point estimates seen before the amendment).
5. Re-score the baseline if the metric/LM/normalizer definition changed; keep historical numbers labeled with their old protocol.

**Real precedent (`moth-50`, `D26`):** `E-023` clause 2b gated `R-S1-cal` `control_en` (300 words) and `switch` (144 words) within 0.5 pp — equal to 1.5 and **0.72 words** — contradicting §8.4 which already marked category ETA report-only. The post-hoc amendment moved clause 2b to report-only while recording the unfavorable point estimates and adding a frozen T-600 veto guard before release.

## 2. Why Seed-Mean Beats Per-Seed Veto

With 2 seeds × 2 one-sided veto tests (e.g. WER and ETA), a true null candidate fails at least one test roughly **10% of the time** by chance (`moth-50`, `E-011` P6 review).

- Average each item's numerator (and denominator for ratios like WER/ETA) across seeds **before** running the paired bootstrap.
- Report every individual seed's point estimate and CI alongside the mean, so seed spread remains visible.
- Never pick the "winning seed" on the veto set or test set; select it on the declared ranking set or dev metric only.

## 3. Quick Power / MDE Sanity Check

Before freezing a threshold `δ` on a slice with `N` reference items/words/terms:

- Compute `N * δ`: if `N * δ < 3` discrete items (e.g. `144 * 0.005 = 0.72` words), the threshold cannot be resolved reliably — downgrade that slice to `report-only`.
- For binary accuracy with `N` rows around `p = 0.7`, rough standard error is `sqrt(p * (1 - p) / N)` (`~0.023` at `N=400`, `~0.072` at `N=40`). Do not gate `0.005` accuracy on a 40-row smoke split unless inspecting exact flips alongside it.
- Note that 3 speakers or 1 external speaker describe a **range**, not a population variance estimate.

## 4. `bootstrap_ci.py` Gate Semantics

- `--veto`: fails (exit `2`) **only** if the CI lies strictly on the worse side of zero (`ci_lo > 0` for `lower`, `ci_hi < 0` for `higher`). A tie (CI includes zero) passes a veto.
- `--min-delta D`: passes (exit `0`) **only** if point improvement meets `D` **and** the CI excludes zero on the improvement side.
- Use identical `--resamples` (e.g. `1000`) and `--seed` (e.g. `0`) across comparisons so CIs are reproducible.
