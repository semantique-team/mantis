# <Experiment ID — Title>

- **Date:** <YYYY-MM-DD>
- **Question:** <one sentence: did this change help?>
- **Status:** running | done | abandoned | withdrawn
- **Verdict:** helped | neutral | hurt | aborted
- **Protocol:** `<link to frozen protocol.md>`
- **Author:** <who ran it>

## Change

Precise delta vs control (code, config, data mixture, LM, decoder, seed, hardware).

| Field | Before (Control) | After (Candidate) |
| --- | --- | --- |
| `<param / artifact / hash>` | `<value>` | `<value>` |

## Metrics

Same split, same normalizer, same units. Regressions get equal column width as gains.

| Split (Role) | Metric | Before | After | Δ (95% CI) | Artifact |
| --- | --- | --- | --- | --- | --- |
| `<dev/ranking>` | `<metric>` | `<val>` | `<val>` | `<+/-val [lo, hi]>` | `<path>` |
| `<veto>` | `<metric>` | `<val>` | `<val>` | `<+/-val [lo, hi]>` | `<path>` |

## Result

<2–5 concise sentences answering the question from the table above. Include negative findings, collapse canaries, and runtime/byte deltas.>

## Limitations & Amendments

- <seeds, splits, power limits, confounds, compute cost, any post-hoc amendment>

## Errata (Append-Only)

*(None.)*
