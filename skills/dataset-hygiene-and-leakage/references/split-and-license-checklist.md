# Split Roles, Licensing, and Leakage Checklist

## 1. Split Roles Table

Every evaluation set gets **one job** so tuning never contaminates final claims:

| Role | Can rank/tune? | Can train? | Reporting rule |
| --- | --- | --- | --- |
| `train` | No | Yes | Pin revision, SHA-256, and repeat multipliers. |
| `dev/ranking` | Yes (models, LMs, decoders) | No | Keep isolated from auxiliary corpora. |
| `veto` | No (veto-only guard) | No | Never select seeds or grid points on it. |
| `reused comparability` | No | No | Label **"reused / repeated read"** in every table. |
| `external test` | No | No | Read once / report-only; state speaker/domain count. |
| `diagnostic` | No | No | Slice analysis only (per-speaker, per-category, OOD). |

**Real failure mode (`moth-50` 900/960 leak):** The frozen `E-031` LM corpus included `text/pool.jsonl`, the pool from which `S1-dev` had been sampled. A 4-gram check caught **900 of 960** `S1-dev` cues exact inside the LM corpus (61.16% 4-gram overlap vs 9.75% on T-600), inflating pre-`E-034c` `S1-dev` scores by ~2 pp. Running `leakage_audit.py` at Stage 1 prevents this before Run 0.

## 2. Auxiliary Corpora Are Training Data

Audit **all** of these against every eval set — not just acoustic/supervised train splits:

- N-gram / neural language-model corpora
- Retrieval / RAG indexes and embedding caches
- Keyword / glossary lists and synonym tables
- Tokenizer / SentencePiece training text
- Synthetic prompt banks and augmentation pools

When using `--spans-field`, check the `one` bucket on multiword terms: terms appearing exactly once in an unpruned LM explain why pruning changes eval scores sharply.

## 3. License and Consent Hygiene

- Record exact license per source (`CC0`, `CC-BY-4.0`, `MIT`, `Apache-2.0`, `CC-BY-NC-4.0`, etc.).
- `CC-BY-NC` or restricted corpora may be used **test-only** if allowed by license — never in training and never redistributed if terms forbid it.
- Verify no commercial-API outputs (e.g. closed ASR/LLM transcripts) and no unauthorized voice cloning enter training labels, transcripts, or LM text.
- Keep deterministic noise-mixing seeds and SNRs frozen across epochs so comparisons stay reproducible.
- Document oversampling explicitly (e.g. gold split `×50` per epoch) and report both raw unique hours/rows and effective exposure.

## 4. Built-in Normalizer Note

`scripts/leakage_audit.py` uses a deterministic lowercase, punctuation-stripping, whitespace-collapsing normalizer. If your project has domain-specific rules (number spelling, apostrophes, accents, code-switch hints), run your canonical normalizer first and pass that field via `--text-field`.

## 5. Windows Data-Pipeline Hygiene

- **Encoding & line endings:** read/write manifests and JSONL strictly as UTF-8 with LF line endings so SHA-256 hashes in `data/sources.lock.json` match across Windows, macOS, and Linux.
- **Short paths:** keep raw datasets, shards, and caches under a short root (e.g. `C:\ml\data`) to avoid Windows `MAX_PATH` issues.
- **CLI invocation:** run `py -3 scripts/leakage_audit.py` (or `python`) if `python3` is unavailable in PowerShell.
