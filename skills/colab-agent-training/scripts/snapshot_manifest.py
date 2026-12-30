#!/usr/bin/env python3
"""Build a deterministic SHA-256 snapshot manifest (and optional tarball) for remote runs.

Prevents stale uploads, hidden uncommitted drift, and accidental secret leaks
when shipping a local working tree to Google Colab or Kaggle.

Exit codes:
  0  manifest (and optional archive) written
  1  invalid arguments or unreadable root
  2  secret-like file detected in included paths (fail-closed)
"""

from __future__ import annotations

import argparse
import fnmatch
import gzip
import hashlib
import json
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Any

DEFAULT_EXCLUDES = (
    ".git/**",
    ".git",
    ".venv/**",
    ".venv",
    "venv/**",
    "venv",
    "**/__pycache__/**",
    "__pycache__/**",
    ".pytest_cache/**",
    "node_modules/**",
    "runs/**",
    "checkpoints/**",
    "models/**",
    "data/raw/**",
    "data/shards/**",
    "*.pt",
    "*.pth",
    "*.onnx",
    "*.bin",
    "*.safetensors",
    "*.wav",
    "*.flac",
)

SECRET_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "id_rsa*",
    "*credentials*.json",
    "*secret*",
)

SAFE_SECRET_EXCEPTIONS = (".env.example", ".env.template")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _matches_any(rel_posix: str, patterns: tuple[str, ...] | list[str]) -> bool:
    name = Path(rel_posix).name
    parts = rel_posix.split("/")
    for pat in patterns:
        if fnmatch.fnmatch(rel_posix, pat) or fnmatch.fnmatch(name, pat):
            return True
        if pat.endswith("/**"):
            prefix = pat[:-3]
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
            if "/" not in prefix and prefix in parts[:-1]:
                return True
    return False


def is_secret_path(rel_posix: str, allow_patterns: list[str]) -> bool:
    name = Path(rel_posix).name
    if name in SAFE_SECRET_EXCEPTIONS:
        return False
    if _matches_any(rel_posix, allow_patterns):
        return False
    return _matches_any(rel_posix, SECRET_PATTERNS)


def git_state(root: Path) -> dict[str, Any]:
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if head.returncode != 0:
            return {"in_repo": False, "head": None, "dirty": None}
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        dirty_lines = [ln for ln in status.stdout.splitlines() if ln.strip()]
        return {
            "in_repo": True,
            "head": head.stdout.strip(),
            "dirty": len(dirty_lines) > 0,
            "dirty_count": len(dirty_lines),
        }
    except OSError:
        return {"in_repo": False, "head": None, "dirty": None}


def pack_deterministic_tar_gz(root: Path, rel_paths: list[str], archive_path: Path) -> str:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with archive_path.open("wb") as raw_out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_out, mtime=0) as gz_out:
            with tarfile.open(fileobj=gz_out, mode="w", format=tarfile.PAX_FORMAT) as tar:
                for rel in rel_paths:
                    full = root / rel
                    info = tar.gettarinfo(str(full), arcname=rel)
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    info.mtime = 0
                    with full.open("rb") as handle:
                        tar.addfile(info, handle)
    return sha256_file(archive_path)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="Workspace root directory")
    parser.add_argument("--out", type=Path, required=True, help="Output manifest JSON path")
    parser.add_argument("--pack", type=Path, default=None, help="Optional output .tar.gz archive")
    parser.add_argument(
        "--exclude", action="append", default=[], metavar="GLOB", help="Extra exclude pattern"
    )
    parser.add_argument(
        "--allow-pattern",
        action="append",
        default=[],
        metavar="GLOB",
        help="Reviewed override for secret-guard false positives",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"error: root directory not found: {root}", file=sys.stderr)
        return 1

    excludes = list(DEFAULT_EXCLUDES) + list(args.exclude)
    out_resolved = args.out.resolve()
    pack_resolved = args.pack.resolve() if args.pack else None

    included: list[str] = []
    secret_hits: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        resolved = path.resolve()
        if resolved == out_resolved or (pack_resolved is not None and resolved == pack_resolved):
            continue
        rel = path.relative_to(root).as_posix()
        if _matches_any(rel, excludes):
            continue
        if is_secret_path(rel, args.allow_pattern):
            secret_hits.append(rel)
            continue
        included.append(rel)

    if secret_hits:
        print("error: secret-like files matched in snapshot:", file=sys.stderr)
        for hit in secret_hits:
            print(f"  - {hit}", file=sys.stderr)
        return 2

    files_meta: list[dict[str, Any]] = []
    total_bytes = 0
    for rel in included:
        full = root / rel
        size = full.stat().st_size
        total_bytes += size
        files_meta.append({"path": rel, "bytes": size, "sha256": sha256_file(full)})

    archive_meta: dict[str, Any] | None = None
    if args.pack is not None:
        archive_sha = pack_deterministic_tar_gz(root, included, args.pack)
        archive_meta = {
            "path": str(args.pack),
            "bytes": args.pack.stat().st_size,
            "sha256": archive_sha,
        }

    manifest: dict[str, Any] = {
        "tool": "snapshot_manifest.py",
        "root": str(root),
        "git": git_state(root),
        "file_count": len(files_meta),
        "total_bytes": total_bytes,
        "files": files_meta,
        "archive": archive_meta,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
