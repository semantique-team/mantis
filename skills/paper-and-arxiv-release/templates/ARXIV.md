# arXiv Submission Sheet — <Model / Paper Title>

The bundle is built and verified locally with `scripts/check_arxiv_bundle.py`.
Submission itself requires the owner's arXiv account and confirmation.

```sh
python3 skills/paper-and-arxiv-release/scripts/check_arxiv_bundle.py \
  --paper-dir paper --main main.tex --bbl paper/build/main.bbl \
  --extra arxiv.sty --extra references.bib \
  --abstract-file paper/arxiv-abstract.txt \
  --strict-ascii --compile-check \
  --pack paper/build/arxiv-bundle.tar.gz
```

## Form Fields

| Field | Value |
| --- | --- |
| Title | `<specific, hype-free title>` |
| Authors | `<confirm names, order, and affiliations>` |
| Primary category | `<e.g. cs.LG / cs.CL>` |
| Cross-lists | `<optional>` |
| Comments | `<pages; code, model, and data URLs>` |
| License | `<owner's choice, e.g. CC BY 4.0>` |
| Abstract chars | `<N / 1920>` |

Plain-text abstract for the web form (≤ 1,920 characters):

> <paste exact plain-text abstract here — no LaTeX macros>

## Owner Checks Before Announcing

1. Confirm author names, order, and affiliations.
2. Confirm categories, cross-lists, and license.
3. Verify endorsement status for the chosen category.
4. Inspect arXiv's own `pdflatex` compile log and PDF preview (local `tectonic`/XeTeX cannot prove `pdflatex` output).
5. Confirm `\date{...}` in `main.tex` matches submission month.
6. After arXiv assigns an ID, add it to `README.md`, `CITATION.cff`, `.zenodo.json`, and the Hugging Face model card (if published).
