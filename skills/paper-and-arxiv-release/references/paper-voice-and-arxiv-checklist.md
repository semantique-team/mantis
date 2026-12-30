# Paper Voice, Metadata Sync, and arXiv Submission Checklist

Grounded in `factory/skills/paper-writing/SKILL.md`, `moth-50/paper/ARXIV.md`, `moth-50/paper/make_arxiv_bundle.py`, `moth-50/CITATION.cff`, and `moth-50/.zenodo.json`.

## 1. Writing Spine and Voice

- **Spine:** Specific hype-free title → self-contained **Abstract** (question, method, key result, one main limit) → **1. Question** → **2. Method** (hyperparameters in tables, run IDs cited) → **3. Results** (tables first, CIs alongside point estimates, regressions in equal columns, unmatched baselines labeled) → **4. Negative Results** (failed/tied arms and stop rules) → **5. Limitations** (exact evidence boundary, never "more evaluation needed") → **Sources**.
- **Voice:** short sentences, present tense for what evidence shows, past tense for what was done. No marketing words (`amazing`, `revolutionary`, `powerful`, `seamless`) and no filler (`very`, `quite`, `in order to`).
- **Evidence rule:** label unverified claims explicitly as `Hypothesis: ...` and keep them out of the abstract. Never compute deltas between non-comparable splits or normalizers.

## 2. arXiv Build Gotchas (`moth-50`)

- **Do not include `main.pdf`:** arXiv compiles your source tarball itself.
- **Include `main.bbl`:** generate it locally before packing so citations resolve without running BibTeX on arXiv.
- **Clean-directory rebuild:** always unpack and recompile in a fresh temp dir (`--compile-check`) so stray repo files do not hide missing references.
- **Engine mismatch (`tectonic`/XeTeX vs `pdflatex`):** arXiv builds with **`pdflatex`**. Keep `.tex`/`.bib` ASCII-only (`--strict-ascii`) and use standard packages; always inspect arXiv's compile log and rendered PDF preview before announcing.
- **Windows builds (MiKTeX / TeX Live):** keep `.tex`/`.bib` files UTF-8/ASCII with LF line endings before packing the tarball, and run `py -3 scripts/check_arxiv_bundle.py` if `python3` is not installed.
- **Form abstract cap:** arXiv's web form enforces **1,920 characters** plain text (shorter than many PDF abstracts — e.g. MOTH-50 trimmed a 2,223-char PDF abstract to a 1,548-char plain-text form abstract).
- **Check `\date{...}`:** update before submission if the month changed.

## 3. Metadata Consistency Checklist

Keep these five artifacts in lockstep before announcing:

- [ ] `main.tex` (authors, order, affiliations, version, exact metrics, `\date`)
- [ ] `ARXIV.md` (form title, categories, comments URL, license, ≤ 1,920-char abstract)
- [ ] `CITATION.cff` (`cff-version: 1.2.0`, `version`, `date-released`, `license`, `authors`, HF/dataset/preprint URLs)
- [ ] `.zenodo.json` (if archiving on Zenodo: creators, `license`, `version`, `related_identifiers`, `CC-BY-NC` non-redistribution note)
- [ ] `MODEL_CARD.md` / `README.md` (exact same version and numbers; add arXiv ID and DOI after assignment)

## 4. Owner Decisions Required Before Submitting

1. Author names, order, and affiliations.
2. Primary arXiv category and cross-lists (e.g. `cs.CL`, `eess.AS`, `cs.LG`).
3. Endorsement (first submission to a category may require an endorser).
4. Paper license (e.g. CC BY 4.0 for paper/data vs Apache-2.0 for code).
5. Explicit confirmation of arXiv's rendered preview before sharing publicly.
