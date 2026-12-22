# Protocol <ID> — <Experiment Title>

- **Status:** frozen <YYYY-MM-DD> (commit BEFORE launching Run 0)
- **Question:** <one sentence>
- **Baseline / Control:** <run ID, checkpoint hash, artifact path>

## 1. Set Roles

| Set | Role (`ranking` / `veto` / `reused` / `external` / `diagnostic`) | Items / Words | Restriction |
| --- | --- | --- | --- |
| `<dev>` | `dev/ranking` | `<N>` | Never train; never leak into auxiliary corpora |
| `<veto>` | `veto` | `<N>` | Never rank or pick seeds on this set |
| `<test>` | `reused comparability` or `external test` | `<N>` | Report reused status; read once if external |

**Hard rules:** <no eval in train; no NC in train; no synthetic in test; etc.>

## 2. Pinned Invariants

| Artifact | Path | SHA-256 |
| --- | --- | --- |
| Normalizer | `<path>` | `<hash>` |
| Tokenizer / Vocab | `<path>` | `<hash>` |
| Train / Eval manifests | `<path>` | `<hash>` |
| Auxiliary LM / Index | `<path>` | `<hash>` |
| Decoder / Inference config | `<params>` | `<hash>` |

## 3. Metrics, Power Check, and Seed Statistic

- **Primary metric(s):** `<name, mode=ratio|mean, direction=lower|higher>`
- **Bootstrap:** paired item-level percentile CI, `1000` resamples, `seed=0`, `95% CI`
- **Power / MDE check:** `<slice N * threshold >= 3 items? low-power slices marked report-only>`
- **Seed policy:** `1` seed for screening (no sub-1 pp claims) | `>= 2` seeds with **per-item seed mean** for promotion
- **Unmatched baselines (context only):** `<larger models scored on same manifest/normalizer>`

## 4. Gate and Stop Rule

- **PASS iff:**
  1. `<primary improvement >= min_delta with CI excluding 0>`
  2. `<veto set CI not strictly worse than control>`
  3. `<byte/latency/numeric constraint satisfied>`
- **On PASS:** <promote / proceed to Stage 4–5 / run confirmation seed>
- **On FAIL:** <keep incumbent / run targeted diagnostic / trigger stop rule and archive line>

## 5. Amendments (Append-Only)

*(None yet. Any change after reading results must be dated, marked `post-hoc`, and explain non-directional rationale + residual risk.)*
