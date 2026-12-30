#!/usr/bin/env python3
"""Dry-run guard verifying a staged Hugging Face release folder before upload.

Checks manifest SHA-256 hashes and byte sizes, required files (default NOTICE),
MODEL_CARD.md version alignment, optional byte ceiling, and secret-like names.
Never touches the network or reads HF_TOKEN.

Exit codes:
  0  staged release verified (safe to review and push)
  1  invalid arguments or malformed manifest
  2  one or more pre-upload verification checks failed
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SECRET_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*token*",
    "*secret*",
    "*credentials*.json",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(manifest_path: Path) -> tuple[str | None, dict[str, dict[str, Any]]]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("manifest must be a JSON object")
    version = str(data["version"]) if data.get("version") is not None else None
    raw_files = data.get("files")
    if not isinstance(raw_files, dict) or not raw_files:
        raise ValueError("manifest must contain a non-empty 'files' object")
    files: dict[str, dict[str, Any]] = {}
    for name, meta in raw_files.items():
        if not isinstance(meta, dict):
            raise ValueError(f"manifest entry for {name!r} must be an object")
        files[str(name)] = meta
    return version, files


def card_names_version(card_text: str, version: str) -> bool:
    lines = card_text.splitlines()
    # Check YAML frontmatter (if present) and the first Markdown H1 heading.
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if version in line:
                return True
    heading = next((line for line in lines if line.startswith("# ")), "")
    return version in heading


def scan_secrets(release_dir: Path) -> list[str]:
    hits: list[str] = []
    for path in sorted(release_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(release_dir).as_posix()
        name = path.name
        if name in (".env.example", ".env.template"):
            continue
        if any(fnmatch.fnmatch(name, p) or fnmatch.fnmatch(rel, p) for p in SECRET_PATTERNS):
            hits.append(rel)
    return hits


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--release-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--card", type=Path, required=True, help="MODEL_CARD.md / README.md")
    parser.add_argument("--version", default=None, help="Version override if omitted in manifest")
    parser.add_argument("--max-bytes", type=int, default=None)
    parser.add_argument(
        "--require-file",
        action="append",
        default=["NOTICE"],
        help="Required non-empty filename in release dir (default: NOTICE); repeatable",
    )
    parser.add_argument("--out", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.release_dir.is_dir():
        print(f"error: release dir not found: {args.release_dir}", file=sys.stderr)
        return 1
    if not args.manifest.is_file():
        print(f"error: manifest not found: {args.manifest}", file=sys.stderr)
        return 1
    if args.max_bytes is not None and args.max_bytes < 0:
        print("error: --max-bytes must be >= 0", file=sys.stderr)
        return 1

    try:
        manifest_version, manifest_files = load_manifest(args.manifest)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    version = args.version or manifest_version
    problems: list[str] = []

    secret_hits = scan_secrets(args.release_dir)
    for hit in secret_hits:
        problems.append(f"secret-like file in release dir: {hit}")

    staged_files: dict[str, dict[str, Any]] = {}
    total_bytes = 0
    for rel, meta in sorted(manifest_files.items()):
        target = args.release_dir / rel
        if not target.is_file():
            problems.append(f"missing manifest file: {rel}")
            continue
        actual_bytes = target.stat().st_size
        actual_sha = sha256_file(target)
        total_bytes += actual_bytes
        staged_files[rel] = {
            "bytes": actual_bytes,
            "sha256": actual_sha,
            "sha256_short": actual_sha[:16],
        }
        if "bytes" in meta and actual_bytes != int(meta["bytes"]):
            problems.append(f"size mismatch for {rel}: expected {meta['bytes']}, got {actual_bytes}")
        if "sha256" in meta and actual_sha != str(meta["sha256"]):
            problems.append(f"sha256 mismatch for {rel}: expected {meta['sha256']}, got {actual_sha}")

    for req in args.require_file:
        req_path = args.release_dir / req
        if not req_path.is_file() or req_path.stat().st_size == 0:
            problems.append(f"required file missing or empty: {req}")

    if args.max_bytes is not None and total_bytes > args.max_bytes:
        problems.append(f"total bytes {total_bytes} exceeds max_bytes {args.max_bytes}")

    if not args.card.is_file():
        problems.append(f"missing model card: {args.card}")
    elif not version:
        problems.append("release version missing (set 'version' in manifest or pass --version)")
    else:
        card_text = args.card.read_text(encoding="utf-8")
        if not card_names_version(card_text, version):
            problems.append(
                f"model card {args.card} heading/frontmatter does not name version {version!r}"
            )

    report: dict[str, Any] = {
        "tool": "verify_hf_stage.py",
        "dry_run": True,
        "release_dir": str(args.release_dir),
        "version": version,
        "card": str(args.card),
        "total_bytes": total_bytes,
        "max_bytes": args.max_bytes,
        "files": staged_files,
        "problems": problems,
        "passed": len(problems) == 0,
    }

    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(payload)

    return 2 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
