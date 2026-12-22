---
name: paper-and-arxiv-release
description: Use optionally (Stage 8) when writing an ML preprint or technical report, aligning CITATION.cff and .zenodo.json metadata, or packaging and checking a clean arXiv LaTeX source tarball.
---

Write an artifact-grounded, hype-free ML preprint and build a self-checked arXiv source bundle that compiles cleanly outside your repo.

> **Optional stage (Stage 8):** Skip this skill completely if you are not writing a paper or preprint. It can also run independently of Stage 7 (`huggingface-model-release`), citing a git release or Zenodo archive instead.

## When to use

- After Stage 6 produces verified evaluation tables, negative results, honest limits, and SHA-256 manifests.
- When drafting a technical report/preprint, syncing `CITATION.cff` / `.zenodo.json`, or preparing an arXiv upload.
- Not for marketing blog posts or papers claiming results without committed run artifacts.

## Workflow

1. Follow the paper spine in [references/paper-voice-and-arxiv-checklist.md](references/paper-voice-and-arxiv-checklist.md): **Abstract → Question → Method → Results (tables first, CIs, unmatched baselines) → Negative Results → Limitations → Sources**. Every number traces to a real artifact.
2. Keep LaTeX sources **ASCII-only** with standard packages (remember: arXiv compiles with `pdflatex`, even if you build locally with `tectonic`/XeTeX).
3. Copy and fill [templates/CITATION.cff](templates/CITATION.cff) (and align `.zenodo.json` if archiving on Zenodo) — confirm authors, order, affiliations, license, version, release date, and URLs match `MODEL_CARD.md`.
4. Copy [templates/ARXIV.md](templates/ARXIV.md) and write the **plain-text form abstract** (≤ 1,920 characters — often shorter than the PDF abstract!).
5. Build `main.bbl` locally, then validate and pack the clean arXiv tarball using [scripts/check_arxiv_bundle.py](scripts/check_arxiv_bundle.py):
   ```sh
   python3 scripts/check_arxiv_bundle.py \
     --paper-dir paper --main main.tex --bbl paper/build/main.bbl \
     --extra arxiv.sty --extra references.bib \
     --abstract-file paper/arxiv-abstract.txt \
     --strict-ascii --compile-check \
     --pack paper/build/arxiv-bundle.tar.gz \
     --out paper/build/bundle-report.json
   ```
   Confirms only referenced files + `main.bbl` are packed (excludes `main.pdf`), verifies no missing `\includegraphics`/`\input`/`\bibliography` targets, checks ≤ 1,920 chars, and recompiles in a clean temp directory.
6. **Hand off manual submission to the owner** (arXiv account, endorsement, category, license, preview compile log). Never submit automatically.
7. Once arXiv assigns an ID, back-populate it into `README.md`, `CITATION.cff`, `.zenodo.json`, and the Hugging Face model card (if published).

## Stop rules

- Stop if any table number cannot be traced to a committed artifact, or if a reused test set / unmatched baseline is unlabeled.
- Stop if `check_arxiv_bundle.py` exits `2` (missing file, missing `main.bbl`, `main.pdf` leaked into pack, abstract > 1,920 chars, non-ASCII under `--strict-ascii`, or compile failure).
- Stop before announcing until the owner inspects arXiv's own `pdflatex` compile preview.

## Handoff

- **Requires:** Stage 6 experiment ledger, verified artifacts, `MODEL_CARD.md`, and author/license decisions.
- **Produces:** preprint source (`main.tex`, `references.bib`, figures/tables), `CITATION.cff`, `ARXIV.md`, and verified `arxiv-bundle.tar.gz`.
- **Next:** *(optional publishing complete)* back-populate arXiv ID / Zenodo DOI across repo and optional Stage 7 card.
- **On failure:** fix missing refs, LaTeX/ASCII issues, or abstract length, and re-run `check_arxiv_bundle.py`.
