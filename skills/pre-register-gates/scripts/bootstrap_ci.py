#!/usr/bin/env python3
"""Paired bootstrap confidence intervals and seed-mean gate evaluation.

Supports ratio metrics (e.g. WER/ETA = sum(num) / sum(den)) and mean per-item
metrics (e.g. accuracy, loss). When multiple --cand-seed files are given,
per-item numerators (and denominators) are averaged across seeds before
bootstrapping, avoiding multi-seed multiple-testing inflation.

Exit codes:
  0  completed (and gate passed, if requested)
  1  invalid arguments, missing file, or ID/schema mismatch
  2  gate or veto check failed
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_records(
    path: Path, id_field: str, num_field: str, den_field: str | None
) -> dict[str, tuple[float, float]]:
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    records: dict[str, tuple[float, float]] = {}
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{idx}: invalid JSON ({exc})") from exc
        if not isinstance(obj, dict) or id_field not in obj or num_field not in obj:
            raise ValueError(f"{path}:{idx}: missing {id_field!r} or {num_field!r}")
        item_id = str(obj[id_field])
        if item_id in records:
            raise ValueError(f"{path}:{idx}: duplicate id {item_id!r}")
        num = float(obj[num_field])
        if not math.isfinite(num):
            raise ValueError(f"{path}:{idx}: non-finite {num_field!r}")
        if den_field is None:
            den = 1.0
        else:
            if den_field not in obj:
                raise ValueError(f"{path}:{idx}: missing {den_field!r}")
            den = float(obj[den_field])
            if not math.isfinite(den) or den < 0.0:
                raise ValueError(f"{path}:{idx}: invalid {den_field!r} ({den})")
        records[item_id] = (num, den)
    if not records:
        raise ValueError(f"{path}: no records loaded")
    return records


def aggregate_metric(pairs: list[tuple[float, float]], mode: str) -> float:
    if mode == "ratio":
        total_den = sum(d for _, d in pairs)
        if total_den <= 0.0:
            raise ValueError("total denominator must be > 0 for ratio mode")
        return sum(n for n, _ in pairs) / total_den
    return sum(n for n, _ in pairs) / len(pairs)


def percentile(sorted_vals: list[float], q: float) -> float:
    pos = (len(sorted_vals) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def paired_bootstrap(
    ref_vals: list[tuple[float, float]],
    cand_vals: list[tuple[float, float]],
    mode: str,
    resamples: int,
    seed: int,
    alpha: float,
) -> tuple[float, float, float, float, float]:
    n = len(ref_vals)
    ref_point = aggregate_metric(ref_vals, mode)
    cand_point = aggregate_metric(cand_vals, mode)
    delta_point = cand_point - ref_point

    rng = random.Random(seed)
    deltas: list[float] = []
    if mode == "ratio":
        r_nums = [p[0] for p in ref_vals]
        r_dens = [p[1] for p in ref_vals]
        c_nums = [p[0] for p in cand_vals]
        c_dens = [p[1] for p in cand_vals]
        for _ in range(resamples):
            rn = rd = cn = cd = 0.0
            for _j in range(n):
                idx = rng.randrange(n)
                rn += r_nums[idx]
                rd += r_dens[idx]
                cn += c_nums[idx]
                cd += c_dens[idx]
            if rd <= 0.0 or cd <= 0.0:
                continue
            deltas.append((cn / cd) - (rn / rd))
    else:
        diffs = [c[0] - r[0] for r, c in zip(ref_vals, cand_vals)]
        for _ in range(resamples):
            total = 0.0
            for _j in range(n):
                total += diffs[rng.randrange(n)]
            deltas.append(total / n)

    if not deltas:
        raise ValueError("bootstrap produced no valid resamples (zero denominator?)")
    deltas.sort()
    lo = percentile(deltas, alpha / 2.0)
    hi = percentile(deltas, 1.0 - alpha / 2.0)
    return ref_point, cand_point, delta_point, lo, hi


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--mode", choices=("ratio", "mean"), required=True)
    parser.add_argument("--ref", type=Path, required=True, help="Reference JSONL")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--cand", type=Path, help="Single candidate JSONL")
    group.add_argument(
        "--cand-seed",
        type=Path,
        action="append",
        help="Candidate seed JSONL; repeatable (averaged per item before bootstrap)",
    )
    parser.add_argument("--id-field", default="id")
    parser.add_argument("--num-field", default="num")
    parser.add_argument("--den-field", default="den", help="Used in ratio mode (default: den)")
    parser.add_argument("--resamples", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--direction", choices=("lower", "higher"), required=True)
    parser.add_argument(
        "--min-delta",
        type=float,
        default=None,
        help="Required improvement magnitude in candidate vs ref units (requires CI to exclude 0)",
    )
    parser.add_argument(
        "--veto",
        action="store_true",
        help="Fail (exit 2) iff the CI lies strictly on the worse side of zero",
    )
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.resamples < 1:
        print("error: --resamples must be >= 1", file=sys.stderr)
        return 1
    if not (0.0 < args.alpha < 1.0):
        print("error: --alpha must lie in (0, 1)", file=sys.stderr)
        return 1
    if args.min_delta is not None and args.min_delta < 0.0:
        print("error: --min-delta must be >= 0", file=sys.stderr)
        return 1

    den_field = args.den_field if args.mode == "ratio" else None
    cand_paths = [args.cand] if args.cand is not None else list(args.cand_seed)

    try:
        ref = load_records(args.ref, args.id_field, args.num_field, den_field)
        seeds = [load_records(p, args.id_field, args.num_field, den_field) for p in cand_paths]
        ref_ids = set(ref)
        for path, rec in zip(cand_paths, seeds):
            if set(rec) != ref_ids:
                missing = sorted(ref_ids - set(rec))[:5]
                extra = sorted(set(rec) - ref_ids)[:5]
                raise ValueError(
                    f"ID mismatch between {args.ref} and {path} "
                    f"(missing={missing}, extra={extra})"
                )

        ordered_ids = sorted(ref_ids)
        ref_vals = [ref[i] for i in ordered_ids]
        seed_reports: list[dict[str, Any]] = []
        for path, rec in zip(cand_paths, seeds):
            c_vals = [rec[i] for i in ordered_ids]
            rp, cp, dp, lo, hi = paired_bootstrap(
                ref_vals, c_vals, args.mode, args.resamples, args.seed, args.alpha
            )
            seed_reports.append(
                {
                    "path": str(path),
                    "sha256": sha256_file(path),
                    "candidate": round(cp, 6),
                    "delta": round(dp, 6),
                    "ci": [round(lo, 6), round(hi, 6)],
                }
            )

        k = len(seeds)
        cand_mean_vals = [
            (
                sum(rec[i][0] for rec in seeds) / k,
                sum(rec[i][1] for rec in seeds) / k,
            )
            for i in ordered_ids
        ]
        ref_point, cand_point, delta_point, ci_lo, ci_hi = paired_bootstrap(
            ref_vals, cand_mean_vals, args.mode, args.resamples, args.seed, args.alpha
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    reasons: list[str] = []
    if args.veto:
        if args.direction == "lower" and ci_lo > 0.0:
            reasons.append(f"veto failed: CI [{ci_lo:.6f}, {ci_hi:.6f}] is strictly above 0 (worse)")
        if args.direction == "higher" and ci_hi < 0.0:
            reasons.append(f"veto failed: CI [{ci_lo:.6f}, {ci_hi:.6f}] is strictly below 0 (worse)")

    if args.min_delta is not None:
        if args.direction == "lower":
            if delta_point > -args.min_delta:
                reasons.append(
                    f"min-delta failed: delta {delta_point:.6f} > -{args.min_delta:.6f}"
                )
            if ci_hi >= 0.0:
                reasons.append(
                    f"min-delta failed: CI [{ci_lo:.6f}, {ci_hi:.6f}] does not exclude 0"
                )
        else:
            if delta_point < args.min_delta:
                reasons.append(
                    f"min-delta failed: delta {delta_point:.6f} < {args.min_delta:.6f}"
                )
            if ci_lo <= 0.0:
                reasons.append(
                    f"min-delta failed: CI [{ci_lo:.6f}, {ci_hi:.6f}] does not exclude 0"
                )

    report: dict[str, Any] = {
        "tool": "bootstrap_ci.py",
        "mode": args.mode,
        "direction": args.direction,
        "n": len(ordered_ids),
        "resamples": args.resamples,
        "seed": args.seed,
        "alpha": args.alpha,
        "ref": {"path": str(args.ref), "sha256": sha256_file(args.ref), "value": round(ref_point, 6)},
        "candidate_seeds": seed_reports,
        "statistic": "seed_mean" if len(seeds) > 1 else "single",
        "candidate": round(cand_point, 6),
        "delta": round(delta_point, 6),
        "ci": [round(ci_lo, 6), round(ci_hi, 6)],
        "gate_reasons": reasons,
        "passed": len(reasons) == 0,
    }

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(payload)

    return 2 if reasons else 0


if __name__ == "__main__":
    raise SystemExit(main())
