# `NOTICE` Hygiene, Errata, and Honest Limits Checklist

## 1. Third-Party Attribution (`NOTICE`) Audit

Run this checklist **before** tagging or publishing any release (prevents `moth-50`'s `0.9.7 → 0.9.8` erratum `D37`, where `NOTICE` mistakenly credited Moth-20's LM instead of MOTH-50's clean `E-034c` LM):

- [ ] Every pretrained backbone/encoder is named with exact repo URL and license (e.g. OpenAI Whisper, MIT; Qwen3.5, license verified).
- [ ] Every bundled auxiliary model (e.g. Silero VAD v5, MIT) matches the actual file hash in the release folder.
- [ ] Every bundled language model / index / vocabulary cites the **exact corpus recipe and version** shipped in this release (not a previous model's LM!).
- [ ] Every dataset used in training lists its license (`CC0`, `CC-BY-4.0`, etc.) and confirms zero `CC-BY-NC` or commercial-API contamination.
- [ ] Any test-only `CC-BY-NC` dataset is marked "test-only, not redistributed".
- [ ] Package `config.json` SHA-256 matches the exact `NOTICE` bytes shipped.

## 2. Append-Only Errata Discipline

Never overwrite old published numbers silently:

- Add a dated **`Erratum <YYYY-MM-DD>`** section explaining what was wrong, which artifacts were withdrawn, what replaced them, and whether runtime weights changed (e.g. `moth-50` `0.9.8-e023-r1` fixed `NOTICE` with byte-identical runtime assets).
- Keep retracted runs in `ledger.md` marked `withdrawn` with a link to the replacement run.

## 3. Concrete Honest Limits (Not Vague Disclaimers)

"More evaluation needed" is **not** a limitation. State exact evidence boundaries (modeled on Moth-20, MOTH-50, and ANT):

- **Speech / domain boundary:** e.g. scripted read speech vs spontaneous conversation; number of training and held-out speakers.
- **External set size:** e.g. `CS-FLEURS-READ` has 176 utterances from **one** speaker — a sanity check, not a speaker range.
- **Weak regimes:** e.g. pure English `49.81%` / `28.20%` WER; near-chance slices (`transaction_risk` on 8 test rows).
- **Formatting & runtime limits:** e.g. lowercase unpunctuated output, Italian spelled-out numbers, 30 s cap, non-streaming, no user glossary, music hallucinations past VAD.
- **Seed coverage:** e.g. single seed per config vs 2 seeds differing by `0.06 pp` dev-macro and `0.82 pp` `S1-dev`.
- **Reused test sets:** explicitly flag sets that informed development multiple times (`T-600`, `S3`).
- **Unmatched baselines:** clearly state larger models differ in parameters, pretraining data, and compute (e.g. 14–80× larger).
