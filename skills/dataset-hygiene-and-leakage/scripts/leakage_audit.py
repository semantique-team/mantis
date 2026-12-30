#!/usr/bin/env python3
"""Audit exact, word n-gram, and optional span overlap across datasets.

Compares a training or auxiliary corpus (e.g. LM text, retrieval pool, glossary)
against one or more evaluation sets using only Python 3.10+ stdlib.

Exit codes:
  0  audit completed (and thresholds passed, if given)
  1  invalid arguments, missing file, or malformed input
  2  configured leakage threshold exceeded
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

_NON_WORD_RE = re.compile(r"[^\w\s]+|_", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    """Deterministic lowercase, punctuation-stripped, whitespace-collapsed text."""
    cleaned = _NON_WORD_RE.sub(" ", text.lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_rows(path: Path, text_field: str, id_field: str) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    raw = path.read_text(encoding="utf-8")
    rows: list[dict[str, Any]] = []
    if path.suffix.lower() == ".jsonl":
        for idx, line in enumerate(raw.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{idx}: invalid JSON ({exc})") from exc
            if not isinstance(obj, dict) or text_field not in obj:
                raise ValueError(f"{path}:{idx}: missing field {text_field!r}")
            if not isinstance(obj[text_field], str):
                raise ValueError(f"{path}:{idx}: field {text_field!r} must be a string")
            row_id = str(obj.get(id_field, idx))
            obj = dict(obj)
            obj["_row_id"] = row_id
            rows.append(obj)
    else:
        for idx, line in enumerate(raw.splitlines(), start=1):
            stripped = line.strip()
            if stripped:
                rows.append({text_field: stripped, "_row_id": str(idx)})
    return rows


def extract_spans(
    row: dict[str, Any], text_field: str, spans_field: str
) -> list[tuple[str, ...]]:
    spans = row.get(spans_field)
    if not spans:
        return []
    tokens = row[text_field].split()
    terms: list[tuple[str, ...]] = []
    for item in spans:
        if (
            not isinstance(item, (list, tuple))
            or len(item) != 2
            or not all(isinstance(x, int) for x in item)
        ):
            raise ValueError(f"invalid span {item!r} in row {row['_row_id']!r}")
        start, end = item
        if start < 0 or end < start or end > len(tokens):
            raise ValueError(f"out-of-range span {item!r} in row {row['_row_id']!r}")
        norm = normalize_text(" ".join(tokens[start:end]))
        if norm:
            terms.append(tuple(norm.split()))
    return terms


def _bucket_counts(
    terms_subset: list[tuple[str, ...]], counts: Counter[tuple[str, ...]]
) -> dict[str, Any]:
    freq = Counter(counts[t] for t in terms_subset)
    n = len(terms_subset)
    return {
        "occurrences": n,
        "zero": freq[0],
        "one": freq[1],
        "two_plus": sum(v for k, v in freq.items() if k >= 2),
        "zero_share": round(freq[0] / n, 4) if n else None,
        "one_share": round(freq[1] / n, 4) if n else None,
    }


def analyse_set(
    rows: list[dict[str, Any]],
    text_field: str,
    spans_field: str | None,
    n_gram: int,
    exact_corpus: set[str],
    corpus_ngrams: set[tuple[str, ...]],
    term_counts: Counter[tuple[str, ...]],
) -> dict[str, Any]:
    sentences = [normalize_text(row[text_field]) for row in rows]
    exact_hits = [row["_row_id"] for row, sent in zip(rows, sentences) if sent and sent in exact_corpus]

    unique_grams: set[tuple[str, ...]] = set()
    total_grams = 0
    hit_grams = 0
    shared_grams: Counter[tuple[str, ...]] = Counter()
    for sent in sentences:
        words = sent.split()
        for i in range(max(0, len(words) - n_gram + 1)):
            gram = tuple(words[i : i + n_gram])
            unique_grams.add(gram)
            total_grams += 1
            if gram in corpus_ngrams:
                hit_grams += 1
                shared_grams[gram] += 1

    unique_present = sum(1 for g in unique_grams if g in corpus_ngrams)
    result: dict[str, Any] = {
        "rows": len(rows),
        "words": sum(len(s.split()) for s in sentences),
        "exact_matches": len(exact_hits),
        "exact_match_ids": exact_hits[:20],
        "ngrams": {
            "n": n_gram,
            "unique": len(unique_grams),
            "unique_present": unique_present,
            "unique_share": round(unique_present / len(unique_grams), 4) if unique_grams else None,
            "occurrences": total_grams,
            "occurrences_present": hit_grams,
            "occurrence_share": round(hit_grams / total_grams, 4) if total_grams else None,
            "top_shared": [
                {"gram": " ".join(g), "count": c} for g, c in shared_grams.most_common(10)
            ],
        },
    }

    if spans_field:
        terms: list[tuple[str, ...]] = []
        for row in rows:
            terms.extend(extract_spans(row, text_field, spans_field))
        unique_terms = sorted(set(terms))
        multiword = [t for t in terms if len(t) >= 2]
        result["spans"] = {
            "field": spans_field,
            "unique": len(unique_terms),
            "unique_multiword": sum(1 for t in unique_terms if len(t) >= 2),
            "all": _bucket_counts(terms, term_counts),
            "multiword": _bucket_counts(multiword, term_counts),
            "one_examples": [" ".join(t) for t in unique_terms if term_counts[t] == 1][:15],
            "zero_examples": [" ".join(t) for t in unique_terms if term_counts[t] == 0][:15],
        }
    return result


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--corpus", type=Path, required=True, help="JSONL or plain-text corpus")
    parser.add_argument(
        "--set",
        dest="sets",
        action="append",
        required=True,
        metavar="LABEL=PATH",
        help="Evaluation set JSONL or text file; repeatable",
    )
    parser.add_argument("--text-field", default="text", help="JSONL text field (default: text)")
    parser.add_argument("--id-field", default="id", help="JSONL ID field (default: id)")
    parser.add_argument(
        "--spans-field",
        default=None,
        help="Optional JSONL token-span field [[start, end], ...] for term frequency buckets",
    )
    parser.add_argument("--n", type=int, default=4, help="Word n-gram size (default: 4)")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report output path")
    parser.add_argument(
        "--fail-on-exact", action="store_true", help="Exit 2 if any set has exact matches > 0"
    )
    parser.add_argument(
        "--fail-on-ngram-share",
        type=float,
        default=None,
        help="Exit 2 if any set's unique or occurrence n-gram overlap share exceeds this value",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.n < 1:
        print("error: --n must be >= 1", file=sys.stderr)
        return 1
    if args.fail_on_ngram_share is not None and not (0.0 <= args.fail_on_ngram_share <= 1.0):
        print("error: --fail-on-ngram-share must be within [0, 1]", file=sys.stderr)
        return 1

    try:
        corpus_rows = load_rows(args.corpus, args.text_field, args.id_field)
        parsed_sets: dict[str, list[dict[str, Any]]] = {}
        for spec in args.sets:
            label, sep, raw_path = spec.partition("=")
            if not sep or not label or not raw_path:
                raise ValueError(f"invalid --set {spec!r}; expected LABEL=PATH")
            if label in parsed_sets:
                raise ValueError(f"duplicate --set label {label!r}")
            parsed_sets[label] = load_rows(Path(raw_path), args.text_field, args.id_field)

        corpus_sentences = [normalize_text(r[args.text_field]) for r in corpus_rows]
        exact_corpus = {s for s in corpus_sentences if s}
        corpus_tokens = [s.split() for s in corpus_sentences]
        corpus_ngrams: set[tuple[str, ...]] = set()
        for words in corpus_tokens:
            for i in range(max(0, len(words) - args.n + 1)):
                corpus_ngrams.add(tuple(words[i : i + args.n]))

        term_counts: Counter[tuple[str, ...]] = Counter()
        if args.spans_field:
            target_terms: set[tuple[str, ...]] = set()
            for rows in parsed_sets.values():
                for row in rows:
                    target_terms.update(extract_spans(row, args.text_field, args.spans_field))
            max_len = max((len(t) for t in target_terms), default=0)
            for words in corpus_tokens:
                for length in range(1, max_len + 1):
                    for i in range(max(0, len(words) - length + 1)):
                        gram = tuple(words[i : i + length])
                        if gram in target_terms:
                            term_counts[gram] += 1

        set_reports = {
            label: analyse_set(
                rows,
                args.text_field,
                args.spans_field,
                args.n,
                exact_corpus,
                corpus_ngrams,
                term_counts,
            )
            for label, rows in parsed_sets.items()
        }
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    violations: list[str] = []
    for label, rep in set_reports.items():
        if args.fail_on_exact and rep["exact_matches"] > 0:
            violations.append(f"{label}: {rep['exact_matches']} exact match(es)")
        if args.fail_on_ngram_share is not None:
            u_share = rep["ngrams"]["unique_share"]
            o_share = rep["ngrams"]["occurrence_share"]
            if u_share is not None and u_share > args.fail_on_ngram_share:
                violations.append(
                    f"{label}: unique {args.n}-gram share {u_share} > {args.fail_on_ngram_share}"
                )
            if o_share is not None and o_share > args.fail_on_ngram_share:
                violations.append(
                    f"{label}: occurrence {args.n}-gram share {o_share} > {args.fail_on_ngram_share}"
                )

    report: dict[str, Any] = {
        "tool": "leakage_audit.py",
        "normalizer": "builtin_lowercase_punct_strip_ws",
        "n_gram": args.n,
        "corpus": {
            "path": str(args.corpus),
            "sha256": sha256_file(args.corpus),
            "rows": len(corpus_rows),
            "words": sum(len(w) for w in corpus_tokens),
        },
        "sets": set_reports,
        "violations": violations,
        "passed": len(violations) == 0,
    }

    payload = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(payload)

    return 2 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
