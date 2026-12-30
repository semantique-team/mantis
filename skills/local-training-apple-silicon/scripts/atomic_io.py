#!/usr/bin/env python3
"""Crash-safe atomic file writes and checkpoint manifest verification.

Import as a helper module during local training, or invoke from the CLI:
  atomic_io.py sha256 <file>
  atomic_io.py verify-manifest <manifest.json>
  atomic_io.py write-json <dest> --input <src|->

Exit codes:
  0  success / manifest intact
  1  invalid arguments or unreadable input
  2  manifest verification failed (missing file, size or SHA-256 mismatch)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_WIN_REPLACE_RETRIES = 6
_WIN_REPLACE_BASE_DELAY_S = 0.05


def _replace_with_retry(src: Path, dst: Path) -> None:
    """Replace dst with src, retrying transient Windows sharing-violation errors."""
    if os.name != "nt":
        os.replace(str(src), str(dst))
        return
    for attempt in range(_WIN_REPLACE_RETRIES):
        try:
            os.replace(str(src), str(dst))
            return
        except PermissionError:
            if attempt == _WIN_REPLACE_RETRIES - 1:
                raise
            time.sleep(_WIN_REPLACE_BASE_DELAY_S * (2**attempt))


def _fsync_dir(directory: Path) -> None:
    try:
        fd = os.open(str(directory), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def atomic_write_bytes(path: str | Path, data: bytes) -> Path:
    """Write bytes atomically via temp file + fsync + os.replace in destination dir."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".tmp", dir=str(dest.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        _replace_with_retry(tmp_path, dest)
        _fsync_dir(dest.parent)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return dest


def atomic_write_text(path: str | Path, text: str, encoding: str = "utf-8") -> Path:
    return atomic_write_bytes(path, text.encode(encoding))


def atomic_write_json(path: str | Path, obj: Any) -> Path:
    payload = json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    return atomic_write_text(path, payload)


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_checkpoint_manifest(
    manifest_path: str | Path,
    *,
    step: int,
    seed: int,
    files: list[str | Path],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record SHA-256 hashes and sizes for a resumable checkpoint atomically."""
    manifest_dest = Path(manifest_path).resolve()
    base_dir = manifest_dest.parent
    entries: dict[str, dict[str, Any]] = {}
    for item in files:
        fpath = Path(item).resolve()
        if not fpath.is_file():
            raise FileNotFoundError(f"checkpoint file missing: {fpath}")
        try:
            key = fpath.relative_to(base_dir).as_posix()
        except ValueError:
            key = str(fpath)
        entries[key] = {
            "bytes": fpath.stat().st_size,
            "sha256": sha256_file(fpath),
        }
    manifest: dict[str, Any] = {
        "step": int(step),
        "seed": int(seed),
        "files": entries,
    }
    if extra:
        manifest["extra"] = extra
    atomic_write_json(manifest_dest, manifest)
    return manifest


def verify_manifest_hashes(manifest_path: str | Path) -> tuple[bool, list[str]]:
    """Verify every file recorded in a checkpoint manifest matches size and SHA-256."""
    mpath = Path(manifest_path).resolve()
    data = json.loads(mpath.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        raise ValueError(f"invalid manifest schema: {mpath}")
    base_dir = mpath.parent
    problems: list[str] = []
    for rel, meta in sorted(data["files"].items()):
        target = Path(rel) if Path(rel).is_absolute() else base_dir / rel
        if not target.is_file():
            problems.append(f"missing: {rel}")
            continue
        actual_bytes = target.stat().st_size
        if "bytes" in meta and actual_bytes != int(meta["bytes"]):
            problems.append(f"size mismatch for {rel}: expected {meta['bytes']}, got {actual_bytes}")
        if "sha256" in meta:
            actual_hash = sha256_file(target)
            if actual_hash != meta["sha256"]:
                problems.append(
                    f"sha256 mismatch for {rel}: expected {meta['sha256']}, got {actual_hash}"
                )
    return (len(problems) == 0), problems


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sha = sub.add_parser("sha256", help="Print SHA-256 hex digest for a file")
    p_sha.add_argument("file", type=Path)

    p_ver = sub.add_parser("verify-manifest", help="Verify checkpoint manifest file hashes")
    p_ver.add_argument("manifest", type=Path)

    p_wj = sub.add_parser("write-json", help="Atomically validate and write JSON file")
    p_wj.add_argument("dest", type=Path)
    p_wj.add_argument("--input", dest="src", default="-", help="Source JSON file or '-' for stdin")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        if args.command == "sha256":
            if not args.file.is_file():
                raise FileNotFoundError(f"file not found: {args.file}")
            print(sha256_file(args.file))
            return 0
        if args.command == "verify-manifest":
            if not args.manifest.is_file():
                raise FileNotFoundError(f"manifest not found: {args.manifest}")
            ok, problems = verify_manifest_hashes(args.manifest)
            print(json.dumps({"passed": ok, "problems": problems}, indent=2, sort_keys=True))
            return 0 if ok else 2
        if args.command == "write-json":
            raw = sys.stdin.read() if args.src == "-" else Path(args.src).read_text(encoding="utf-8")
            obj = json.loads(raw)
            atomic_write_json(args.dest, obj)
            return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
