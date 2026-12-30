#!/usr/bin/env python3
"""Calibration metrics, temperature scaling, risk-coverage, and subgroup breakdown.

Handles variable candidate set sizes per example using Python 3.10+ stdlib only.
Fit temperature strictly on a validation split (--fit-temperature), then apply
it to test/OOD splits (--temperature T).

Exit codes:
  0  report generated
  1  invalid arguments, missing file, or malformed/non-finite row
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def softmax(logits: list[float], temperature: float = 1.0) -> list[float]:
    scaled = [x / temperature for x in logits]
    m = max(scaled)
    exps = [math.exp(x - m) for x in scaled]
    total = sum(exps)
    return [e / total for e in exps]


def load_rows(
    path: Path, group_field: str | None
) -> list[tuple[int, list[float], str, str | None]]:
    """Return list of (label, values, kind['logits'|'probs'], group)."""
    if not path.is_file():
        raise FileNotFoundError(f"file not found: {path}")
    rows: list[tuple[int, list[float], str, str | None]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{idx}: invalid JSON ({exc})") from exc
        if not isinstance(obj, dict) or "label" not in obj:
            raise ValueError(f"{path}:{idx}: missing 'label'")
        label = obj["label"]
        if not isinstance(label, int) or isinstance(label, bool):
            raise ValueError(f"{path}:{idx}: 'label' must be an int")
        has_logits = "logits" in obj
        has_probs = "probs" in obj
        if has_logits == has_probs:
            raise ValueError(f"{path}:{idx}: provide exactly one of 'logits' or 'probs'")
        kind = "logits" if has_logits else "probs"
        vals = obj[kind]
        if not isinstance(vals, list) or len(vals) < 2:
            raise ValueError(f"{path}:{idx}: {kind!r} must be a list of length >= 2")
        fvals = [float(v) for v in vals]
        if any(not math.isfinite(v) for v in fvals):
            raise ValueError(f"{path}:{idx}: non-finite value in {kind!r}")
        if not (0 <= label < len(fvals)):
            raise ValueError(f"{path}:{idx}: label {label} out of range for {len(fvals)} candidates")
        if kind == "probs":
            if any(v < 0.0 for v in fvals) or sum(fvals) <= 0.0:
                raise ValueError(f"{path}:{idx}: invalid probability vector")
            total = sum(fvals)
            fvals = [v / total for v in fvals]
        group = None
        if group_field and group_field in obj and obj[group_field] is not None:
            group = str(obj[group_field])
        rows.append((label, fvals, kind, group))
    if not rows:
        raise ValueError(f"{path}: no rows loaded")
    return rows


def mean_nll_from_logits(
    rows: list[tuple[int, list[float], str, str | None]], temperature: float
) -> float:
    total = 0.0
    for label, logits, _, _ in rows:
        probs = softmax(logits, temperature)
        total += -math.log(max(probs[label], 1e-12))
    return total / len(rows)


def fit_temperature_1d(rows: list[tuple[int, list[float], str, str | None]]) -> float:
    """Minimize NLL over log(T) in [-4.0, 4.0] via grid + golden-section search."""
    if any(kind != "logits" for _, _, kind, _ in rows):
        raise ValueError("--fit-temperature requires 'logits' in every row")
    lo_grid, hi_grid, steps = -4.0, 4.0, 80
    best_x = 0.0
    best_val = float("inf")
    step = (hi_grid - lo_grid) / steps
    for i in range(steps + 1):
        x = lo_grid + i * step
        val = mean_nll_from_logits(rows, math.exp(x))
        if val < best_val:
            best_val = val
            best_x = x

    a = max(lo_grid, best_x - 2.0 * step)
    b = min(hi_grid, best_x + 2.0 * step)
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc = mean_nll_from_logits(rows, math.exp(c))
    fd = mean_nll_from_logits(rows, math.exp(d))
    for _ in range(40):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - phi * (b - a)
            fc = mean_nll_from_logits(rows, math.exp(c))
        else:
            a, c, fc = c, d, fd
            d = a + phi * (b - a)
            fd = mean_nll_from_logits(rows, math.exp(d))
    return math.exp(0.5 * (a + b))


def expected_calibration_error(
    confidences: list[float], corrects: list[bool], bins: int
) -> tuple[float, list[dict[str, Any]]]:
    n = len(confidences)
    ece = 0.0
    table: list[dict[str, Any]] = []
    for b in range(bins):
        lo = b / bins
        hi = (b + 1) / bins
        idxs = [
            i
            for i, conf in enumerate(confidences)
            if (lo <= conf <= hi if b == bins - 1 else lo <= conf < hi)
        ]
        if not idxs:
            table.append({"bin": b, "range": [round(lo, 4), round(hi, 4)], "count": 0})
            continue
        avg_conf = sum(confidences[i] for i in idxs) / len(idxs)
        avg_acc = sum(1.0 for i in idxs if corrects[i]) / len(idxs)
        weight = len(idxs) / n
        ece += weight * abs(avg_acc - avg_conf)
        table.append(
            {
                "bin": b,
                "range": [round(lo, 4), round(hi, 4)],
                "count": len(idxs),
                "confidence": round(avg_conf, 6),
                "accuracy": round(avg_acc, 6),
            }
        )
    return ece, table


def risk_coverage(
    confidences: list[float], corrects: list[bool]
) -> tuple[list[float], list[float], list[float], list[float], float, float]:
    order = sorted(range(len(confidences)), key=lambda i: -confidences[i])
    n = len(order)
    thresholds: list[float] = []
    coverages: list[float] = []
    risks: list[float] = []
    accuracies: list[float] = []
    errors = 0
    for k, idx in enumerate(order, start=1):
        if not corrects[idx]:
            errors += 1
        cov = k / n
        rsk = errors / k
        thresholds.append(confidences[idx])
        coverages.append(cov)
        risks.append(rsk)
        accuracies.append(1.0 - rsk)
    aurc = sum(risks) / n
    total_correct = sum(1 for c in corrects if c)
    oracle_errors = 0
    oracle_risk_sum = 0.0
    for k in range(1, n + 1):
        if k > total_correct:
            oracle_errors += 1
        oracle_risk_sum += oracle_errors / k
    e_aurc = aurc - (oracle_risk_sum / n)
    return thresholds, coverages, risks, accuracies, aurc, e_aurc


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--input", type=Path, required=True, help="Input JSONL file")
    parser.add_argument("--bins", type=int, default=15, help="ECE bin count (default: 15)")
    tgroup = parser.add_mutually_exclusive_group()
    tgroup.add_argument(
        "--fit-temperature",
        action="store_true",
        help="Fit scalar temperature T by NLL minimization on this file (use val split only)",
    )
    tgroup.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Apply a previously fitted positive temperature T",
    )
    parser.add_argument("--target-risk", type=float, default=None)
    parser.add_argument("--coverage", type=float, action="append", default=[])
    parser.add_argument("--group-field", default="group")
    parser.add_argument("--out", type=Path, default=None, help="Optional JSON report path")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.bins < 1:
        print("error: --bins must be >= 1", file=sys.stderr)
        return 1
    if args.temperature is not None and (not math.isfinite(args.temperature) or args.temperature <= 0.0):
        print("error: --temperature must be finite and > 0", file=sys.stderr)
        return 1
    if args.target_risk is not None and not (0.0 <= args.target_risk <= 1.0):
        print("error: --target-risk must lie in [0, 1]", file=sys.stderr)
        return 1
    for cov in args.coverage:
        if not (0.0 < cov <= 1.0):
            print("error: --coverage must lie in (0, 1]", file=sys.stderr)
            return 1

    try:
        rows = load_rows(args.input, args.group_field)
        temp = 1.0
        nll_before: float | None = None
        if args.fit_temperature:
            nll_before = mean_nll_from_logits(rows, 1.0)
            temp = fit_temperature_1d(rows)
        elif args.temperature is not None:
            if any(kind != "logits" for _, _, kind, _ in rows):
                raise ValueError("--temperature requires 'logits' in every row")
            temp = args.temperature

        confidences: list[float] = []
        corrects: list[bool] = []
        nll_sum = 0.0
        brier_sum = 0.0
        entropy_sum = 0.0
        groups: dict[str, list[bool]] = {}
        for label, vals, kind, group in rows:
            probs = softmax(vals, temp) if kind == "logits" else vals
            pred = max(range(len(probs)), key=lambda i: probs[i])
            correct = pred == label
            confidences.append(max(probs))
            corrects.append(correct)
            nll_sum += -math.log(max(probs[label], 1e-12))
            brier_sum += sum((p - (1.0 if i == label else 0.0)) ** 2 for i, p in enumerate(probs))
            entropy_sum += -sum(p * math.log(p) for p in probs if p > 0.0)
            if group is not None:
                groups.setdefault(group, []).append(correct)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    n = len(rows)
    ece, bin_table = expected_calibration_error(confidences, corrects, args.bins)
    thresholds, coverages, risks, accuracies, aurc, e_aurc = risk_coverage(confidences, corrects)

    acc_at_cov: dict[str, float | None] = {}
    for target_cov in args.coverage:
        hit = next((acc for cov, acc in zip(coverages, accuracies) if cov >= target_cov), None)
        acc_at_cov[f"{target_cov:.4f}"] = round(hit, 6) if hit is not None else None

    threshold_at_risk: float | None = None
    if args.target_risk is not None:
        feasible = [i for i, r in enumerate(risks) if r <= args.target_risk]
        if feasible:
            threshold_at_risk = round(thresholds[feasible[-1]], 6)

    group_report = {
        g: {"n": len(hits), "accuracy": round(sum(1 for h in hits if h) / len(hits), 6)}
        for g, hits in sorted(groups.items())
    }

    report: dict[str, Any] = {
        "tool": "ece_calibration.py",
        "n": n,
        "temperature": round(temp, 6),
        "nll_before": round(nll_before, 6) if nll_before is not None else None,
        "accuracy": round(sum(1 for c in corrects if c) / n, 6),
        "nll": round(nll_sum / n, 6),
        "brier": round(brier_sum / n, 6),
        "ece": round(ece, 6),
        "bins": args.bins,
        "mean_entropy": round(entropy_sum / n, 6),
        "aurc": round(aurc, 6),
        "e_aurc": round(e_aurc, 6),
        "accuracy_at_coverage": acc_at_cov,
        "threshold_at_target_risk": threshold_at_risk,
        "groups": group_report,
        "calibration_bins": bin_table,
    }

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
