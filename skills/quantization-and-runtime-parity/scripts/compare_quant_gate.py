#!/usr/bin/env python3
"""Gate quantized/exported candidate outputs against a fresh fp32/fp16 reference.

Verifies exact ID-set alignment, catches NaN/Inf/all-zero probability breakdowns,
checks metric drop and ECE drift tolerances, counts argmax flips, and optionally
validates a release bundle directory against a strict byte ceiling.

Exit codes:
  0  all configured checks passed
  1  invalid arguments, missing file, or ID/schema mismatch
  2  one or more quality, numeric, flip, or byte-budget gates failed
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compute_ece(confidences: list[float], corrects: list[bool], bins: int) -> float:
    n = len(confidences)
    ece = 0.0
    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        idxs = [
            i
            for i, conf in enumerate(confidences)
            if (lo <= conf <= hi if b == bins - 1 else lo <= conf < hi)
        ]
        if not idxs:
            continue
        avg_conf = sum(confidences[i] for i in idxs) / len(idxs)
        avg_acc = sum(1.0 for i in idxs if corrects[i]) / len(idxs)
        ece += (len(idxs) / n) * abs(avg_acc - avg_conf)
    return ece


def load_jsonl(path: Path, id_field: str) -> dict[str, dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    rows: dict[str, dict[str, Any]] = {}
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{idx}: invalid JSON ({exc})") from exc
        if not isinstance(obj, dict) or id_field not in obj:
            raise ValueError(f"{path}:{idx}: missing id field {id_field!r}")
        item_id = str(obj[id_field])
        if item_id in rows:
            raise ValueError(f"{path}:{idx}: duplicate id {item_id!r}")
        rows[item_id] = obj
    if not rows:
        raise ValueError(f"{path}: no records loaded")
    return rows


def check_probs(probs: Any, item_id: str, side: str) -> tuple[list[float] | None, str | None]:
    if not isinstance(probs, list) or len(probs) == 0:
        return None, f"{side} id={item_id}: empty or invalid probs"
    vals: list[float] = []
    for v in probs:
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            return None, f"{side} id={item_id}: non-numeric probability {v!r}"
        fv = float(v)
        if not math.isfinite(fv):
            return None, f"{side} id={item_id}: non-finite probability ({fv})"
        vals.append(fv)
    if all(v == 0.0 for v in vals):
        return None, f"{side} id={item_id}: all-zero probability vector"
    total = sum(vals)
    if total <= 0.0:
        return None, f"{side} id={item_id}: non-positive probability sum ({total})"
    return vals, None


def inspect_bundle(bundle_dir: Path, max_bytes: int | None) -> tuple[dict[str, Any], list[str]]:
    if not bundle_dir.is_dir():
        raise FileNotFoundError(f"bundle dir not found: {bundle_dir}")
    files: dict[str, dict[str, Any]] = {}
    total = 0
    for path in sorted(bundle_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(bundle_dir).as_posix()
        size = path.stat().st_size
        total += size
        files[rel] = {"bytes": size, "sha256": sha256_file(path)}
    failures: list[str] = []
    if max_bytes is not None and total > max_bytes:
        failures.append(f"bundle bytes {total} > max_bytes {max_bytes}")
    return {"dir": str(bundle_dir), "total_bytes": total, "max_bytes": max_bytes, "files": files}, failures


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--ref", type=Path, required=True, help="Fresh fp32/fp16 reference JSONL")
    parser.add_argument("--cand", type=Path, required=True, help="Quantized/exported candidate JSONL")
    parser.add_argument("--id-field", default="id")
    parser.add_argument("--label-field", default="label")
    parser.add_argument("--probs-field", default="probs")
    parser.add_argument("--pred-field", default="pred")
    parser.add_argument(
        "--score-field",
        default=None,
        help="Numeric per-item metric (e.g. WER/loss); mutually exclusive with accuracy mode",
    )
    parser.add_argument("--direction", choices=("higher", "lower"), default="higher")
    parser.add_argument("--max-metric-drop", type=float, default=0.005)
    parser.add_argument("--max-ece-delta", type=float, default=0.02)
    parser.add_argument("--max-flip-rate", type=float, default=None)
    parser.add_argument("--bins", type=int, default=15)
    parser.add_argument("--bundle-dir", type=Path, default=None)
    parser.add_argument("--max-bytes", type=int, default=None)
    parser.add_argument("--out", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.max_metric_drop < 0.0 or args.max_ece_delta < 0.0:
        print("error: tolerances must be >= 0", file=sys.stderr)
        return 1
    if args.max_flip_rate is not None and not (0.0 <= args.max_flip_rate <= 1.0):
        print("error: --max-flip-rate must lie in [0, 1]", file=sys.stderr)
        return 1
    if args.bins < 1:
        print("error: --bins must be >= 1", file=sys.stderr)
        return 1

    try:
        ref_rows = load_jsonl(args.ref, args.id_field)
        cand_rows = load_jsonl(args.cand, args.id_field)
        if set(ref_rows) != set(cand_rows):
            missing = sorted(set(ref_rows) - set(cand_rows))[:5]
            extra = sorted(set(cand_rows) - set(ref_rows))[:5]
            raise ValueError(f"ID mismatch (missing={missing}, extra={extra})")
        ids = sorted(ref_rows)
        bundle_report: dict[str, Any] | None = None
        bundle_failures: list[str] = []
        if args.bundle_dir is not None:
            bundle_report, bundle_failures = inspect_bundle(args.bundle_dir, args.max_bytes)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    failures: list[str] = list(bundle_failures)
    numeric_errors: list[str] = []
    ref_confs: list[float] = []
    cand_confs: list[float] = []
    ref_hits: list[bool] = []
    cand_hits: list[bool] = []
    flipped_ids: list[str] = []
    flip_comparable = 0
    ece_comparable = True

    ref_scores: list[float] = []
    cand_scores: list[float] = []

    try:
        for item_id in ids:
            r = ref_rows[item_id]
            c = cand_rows[item_id]

            r_has_probs = args.probs_field in r
            c_has_probs = args.probs_field in c
            r_probs: list[float] | None = None
            c_probs: list[float] | None = None
            if r_has_probs or c_has_probs:
                if r_has_probs:
                    r_probs, err = check_probs(r.get(args.probs_field), item_id, "ref")
                    if err:
                        numeric_errors.append(err)
                if c_has_probs:
                    c_probs, err = check_probs(c.get(args.probs_field), item_id, "cand")
                    if err:
                        numeric_errors.append(err)
            else:
                ece_comparable = False

            if args.score_field is not None:
                if args.score_field not in r or args.score_field not in c:
                    raise ValueError(f"id={item_id}: missing score field {args.score_field!r}")
                rs = float(r[args.score_field])
                cs = float(c[args.score_field])
                if not math.isfinite(rs):
                    numeric_errors.append(f"ref id={item_id}: non-finite score ({rs})")
                elif not math.isfinite(cs):
                    numeric_errors.append(f"cand id={item_id}: non-finite score ({cs})")
                else:
                    ref_scores.append(rs)
                    cand_scores.append(cs)
                if args.pred_field in r and args.pred_field in c:
                    flip_comparable += 1
                    if r[args.pred_field] != c[args.pred_field]:
                        flipped_ids.append(item_id)
                elif r_probs is not None and c_probs is not None:
                    flip_comparable += 1
                    if max(range(len(r_probs)), key=lambda i: r_probs[i]) != max(
                        range(len(c_probs)), key=lambda i: c_probs[i]
                    ):
                        flipped_ids.append(item_id)
            else:
                if args.label_field not in r or args.label_field not in c:
                    raise ValueError(f"id={item_id}: missing label field {args.label_field!r}")
                if r[args.label_field] != c[args.label_field]:
                    raise ValueError(f"id={item_id}: label mismatch between ref and cand")
                label = r[args.label_field]

                if r_probs is not None:
                    r_pred = max(range(len(r_probs)), key=lambda i: r_probs[i])
                    ref_confs.append(max(r_probs))
                elif args.pred_field in r:
                    r_pred = r[args.pred_field]
                    ece_comparable = False
                else:
                    raise ValueError(f"ref id={item_id}: need {args.probs_field!r} or {args.pred_field!r}")

                if c_probs is not None:
                    c_pred = max(range(len(c_probs)), key=lambda i: c_probs[i])
                    cand_confs.append(max(c_probs))
                elif args.pred_field in c:
                    c_pred = c[args.pred_field]
                    ece_comparable = False
                elif c_has_probs:
                    # Already recorded as numeric error (NaN/Inf/all-zero).
                    continue
                else:
                    raise ValueError(f"cand id={item_id}: need {args.probs_field!r} or {args.pred_field!r}")

                if r_has_probs != c_has_probs:
                    ece_comparable = False
                ref_hits.append(r_pred == label)
                cand_hits.append(c_pred == label)
                flip_comparable += 1
                if r_pred != c_pred:
                    flipped_ids.append(item_id)
    except (ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if numeric_errors:
        failures.extend(numeric_errors[:20])

    ref_metric: float | None = None
    cand_metric: float | None = None
    metric_delta: float | None = None
    metric_drop: float | None = None
    ref_ece: float | None = None
    cand_ece: float | None = None
    ece_delta: float | None = None

    if not numeric_errors:
        if args.score_field is not None:
            ref_metric = sum(ref_scores) / len(ref_scores)
            cand_metric = sum(cand_scores) / len(cand_scores)
        else:
            ref_metric = sum(1.0 for h in ref_hits if h) / len(ref_hits)
            cand_metric = sum(1.0 for h in cand_hits if h) / len(cand_hits)
        metric_delta = cand_metric - ref_metric
        metric_drop = (ref_metric - cand_metric) if args.direction == "higher" else (cand_metric - ref_metric)
        if metric_drop > args.max_metric_drop:
            failures.append(
                f"metric drop {metric_drop:.6f} > max_metric_drop {args.max_metric_drop:.6f}"
            )

        if args.score_field is None and ece_comparable and len(ref_confs) == len(ids) and len(cand_confs) == len(ids):
            ref_ece = compute_ece(ref_confs, ref_hits, args.bins)
            cand_ece = compute_ece(cand_confs, cand_hits, args.bins)
            ece_delta = abs(cand_ece - ref_ece)
            if ece_delta > args.max_ece_delta:
                failures.append(f"ece delta {ece_delta:.6f} > max_ece_delta {args.max_ece_delta:.6f}")

    flip_rate = (len(flipped_ids) / flip_comparable) if flip_comparable else None
    if args.max_flip_rate is not None and flip_rate is not None and flip_rate > args.max_flip_rate:
        failures.append(f"flip rate {flip_rate:.6f} > max_flip_rate {args.max_flip_rate:.6f}")

    report: dict[str, Any] = {
        "tool": "compare_quant_gate.py",
        "n": len(ids),
        "direction": args.direction,
        "numeric_errors": numeric_errors[:20],
        "metric": {
            "kind": args.score_field if args.score_field is not None else "accuracy",
            "ref": round(ref_metric, 6) if ref_metric is not None else None,
            "cand": round(cand_metric, 6) if cand_metric is not None else None,
            "delta": round(metric_delta, 6) if metric_delta is not None else None,
            "drop": round(metric_drop, 6) if metric_drop is not None else None,
            "max_metric_drop": args.max_metric_drop,
        },
        "ece": {
            "ref": round(ref_ece, 6) if ref_ece is not None else None,
            "cand": round(cand_ece, 6) if cand_ece is not None else None,
            "abs_delta": round(ece_delta, 6) if ece_delta is not None else None,
            "max_ece_delta": args.max_ece_delta,
        },
        "flips": {
            "compared": flip_comparable,
            "count": len(flipped_ids),
            "rate": round(flip_rate, 6) if flip_rate is not None else None,
            "max_flip_rate": args.max_flip_rate,
            "ids": flipped_ids[:20],
        },
        "bundle": bundle_report,
        "failures": failures,
        "passed": len(failures) == 0,
    }

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(payload)

    return 2 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
