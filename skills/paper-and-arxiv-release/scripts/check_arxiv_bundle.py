#!/usr/bin/env python3
"""Validate and optionally pack a clean arXiv LaTeX source bundle.

Parses \\includegraphics, \\input, \\include, and \\bibliography commands
(ignoring comments), checks referenced files exist, refuses main.pdf in the
archive, checks ASCII-only compatibility for pdflatex, validates arXiv's
plain-text abstract limit, and optionally recompiles in a clean temp dir.

Exit codes:
  0  checks passed (and archive packed / compiled, if requested)
  1  invalid arguments or missing paper directory / main .tex file
  2  bundle, abstract, ASCII, or compile check failed
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

_COMMENT_RE = re.compile(r"(?<!\\)%[^\n]*")
_INCLUDE_RE = re.compile(
    r"\\(?:includegraphics(?:\[[^\]]*\])?|input|include)\s*\{([^}]+)\}"
)
_BIB_RE = re.compile(r"\\bibliography\s*\{([^}]+)\}")

_GRAPHIC_EXTS = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps")
_TEX_EXTS = ("", ".tex")
_BIB_EXTS = ("", ".bib")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def strip_comments(tex: str) -> str:
    return _COMMENT_RE.sub("", tex)


def resolve_ref(paper_dir: Path, raw: str, exts: tuple[str, ...]) -> Path | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    for ext in exts:
        candidate = paper_dir / (cleaned + ext)
        if candidate.is_file():
            return candidate
    return None


def find_non_ascii(path: Path) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    data = path.read_bytes()
    for line_no, line in enumerate(data.splitlines(), start=1):
        for col, b in enumerate(line, start=1):
            if b >= 128:
                hits.append({"file": path.name, "line": line_no, "col": col, "byte": b})
                if len(hits) >= 10:
                    return hits
    return hits


def pack_tar_gz(stage_map: dict[str, Path], archive_path: Path) -> str:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with archive_path.open("wb") as raw_out:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_out, mtime=0) as gz_out:
            with tarfile.open(fileobj=gz_out, mode="w", format=tarfile.PAX_FORMAT) as tar:
                for arcname in sorted(stage_map):
                    full = stage_map[arcname]
                    info = tar.gettarinfo(str(full), arcname=arcname)
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    info.mtime = 0
                    with full.open("rb") as handle:
                        tar.addfile(info, handle)
    return sha256_file(archive_path)


def compile_in_clean_dir(stage_map: dict[str, Path], main_name: str) -> tuple[bool, str]:
    tectonic = shutil.which("tectonic")
    pdflatex = shutil.which("pdflatex")
    if tectonic is None and pdflatex is None:
        return False, "no LaTeX engine found on PATH (need tectonic or pdflatex)"
    with tempfile.TemporaryDirectory(prefix="mantis-arxiv-") as tmp:
        tmp_path = Path(tmp)
        for arcname, full in stage_map.items():
            dest = tmp_path / arcname
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(full, dest)
        if tectonic is not None:
            cmd = [tectonic, "-X", "compile", main_name]
        else:
            cmd = [pdflatex, "-interaction=nonstopmode", "-halt-on-error", main_name]
        res = subprocess.run(
            cmd,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if res.returncode != 0:
            tail = (res.stdout + "\n" + res.stderr).strip()[-1000:]
            return False, f"compile failed ({' '.join(cmd)}): {tail}"
    return True, f"compiled with {Path(cmd[0]).name}"


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--paper-dir", type=Path, default=Path("."))
    parser.add_argument("--main", default="main.tex")
    parser.add_argument("--bbl", type=Path, default=None, help="Defaults to <paper-dir>/main.bbl")
    parser.add_argument(
        "--extra", action="append", default=[], help="Extra relative file to stage (e.g. arxiv.sty)"
    )
    parser.add_argument("--abstract-file", type=Path, default=None)
    parser.add_argument("--max-abstract-chars", type=int, default=1920)
    parser.add_argument("--pack", type=Path, default=None, help="Write clean .tar.gz archive")
    parser.add_argument("--compile-check", action="store_true")
    parser.add_argument("--strict-ascii", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    paper_dir = args.paper_dir.resolve()
    main_path = paper_dir / args.main
    if not paper_dir.is_dir() or not main_path.is_file():
        print(f"error: main tex file not found: {main_path}", file=sys.stderr)
        return 1
    if args.max_abstract_chars < 1:
        print("error: --max-abstract-chars must be >= 1", file=sys.stderr)
        return 1

    problems: list[str] = []
    warnings: list[str] = []
    stage_map: dict[str, Path] = {}

    def add_staged(full: Path, arcname: str | None = None) -> None:
        if arcname is None:
            arcname = full.resolve().relative_to(paper_dir).as_posix()
        if arcname == "main.pdf" or arcname.endswith("/main.pdf"):
            problems.append(f"refusing to include compiled PDF in bundle: {arcname}")
            return
        if arcname.startswith("build/"):
            problems.append(f"refusing to include build intermediate in bundle: {arcname}")
            return
        stage_map[arcname] = full.resolve()

    add_staged(main_path, args.main.replace("\\", "/"))
    main_text = strip_comments(main_path.read_text(encoding="utf-8", errors="replace"))

    # Parse references from main.tex and any included .tex files.
    to_scan: list[str] = [main_text]
    scanned_paths: set[Path] = {main_path.resolve()}
    while to_scan:
        body = to_scan.pop(0)
        for match in _INCLUDE_RE.finditer(body):
            cmd_text = match.group(0)
            target_raw = match.group(1)
            is_graphic = cmd_text.startswith("\\includegraphics")
            exts = _GRAPHIC_EXTS if is_graphic else _TEX_EXTS
            resolved = resolve_ref(paper_dir, target_raw, exts)
            if resolved is None:
                problems.append(f"missing referenced file: {target_raw}")
                continue
            add_staged(resolved)
            if not is_graphic and resolved.resolve() not in scanned_paths:
                scanned_paths.add(resolved.resolve())
                to_scan.append(strip_comments(resolved.read_text(encoding="utf-8", errors="replace")))

        for bib_match in _BIB_RE.finditer(body):
            for bib_name in bib_match.group(1).split(","):
                resolved_bib = resolve_ref(paper_dir, bib_name, _BIB_EXTS)
                if resolved_bib is None:
                    problems.append(f"missing bibliography file: {bib_name.strip()}")
                    continue
                add_staged(resolved_bib)

    for rel in args.extra:
        extra_path = paper_dir / rel
        if not extra_path.is_file():
            problems.append(f"missing extra file: {rel}")
            continue
        add_staged(extra_path, rel.replace("\\", "/"))

    bbl_path = args.bbl.resolve() if args.bbl else (paper_dir / (Path(args.main).stem + ".bbl"))
    if bbl_path.is_file():
        add_staged(bbl_path, Path(args.main).stem + ".bbl")
    elif args.pack is not None:
        problems.append(f"missing compiled bibliography (.bbl) required for arXiv pack: {bbl_path}")

    non_ascii_hits: list[dict[str, Any]] = []
    for arcname, full in sorted(stage_map.items()):
        if full.suffix.lower() in (".tex", ".bib"):
            non_ascii_hits.extend(find_non_ascii(full))
    if non_ascii_hits:
        msg = f"found non-ASCII bytes in .tex/.bib sources ({len(non_ascii_hits)} sample hit(s))"
        if args.strict_ascii:
            problems.append(msg)
        else:
            warnings.append(msg)

    abstract_chars: int | None = None
    if args.abstract_file is not None:
        if not args.abstract_file.is_file():
            print(f"error: abstract file not found: {args.abstract_file}", file=sys.stderr)
            return 1
        abstract_text = args.abstract_file.read_text(encoding="utf-8").strip()
        abstract_chars = len(abstract_text)
        if abstract_chars > args.max_abstract_chars:
            problems.append(
                f"plain-text abstract is {abstract_chars} chars > limit {args.max_abstract_chars}"
            )

    archive_meta: dict[str, Any] | None = None
    if args.pack is not None and not problems:
        archive_sha = pack_tar_gz(stage_map, args.pack)
        archive_meta = {
            "path": str(args.pack),
            "bytes": args.pack.stat().st_size,
            "sha256": archive_sha,
        }

    compile_status: str | None = None
    if args.compile_check and not problems:
        ok, compile_status = compile_in_clean_dir(stage_map, args.main)
        if not ok:
            problems.append(compile_status)

    report: dict[str, Any] = {
        "tool": "check_arxiv_bundle.py",
        "paper_dir": str(paper_dir),
        "main": args.main,
        "staged_files": sorted(stage_map),
        "abstract_chars": abstract_chars,
        "max_abstract_chars": args.max_abstract_chars,
        "non_ascii_hits": non_ascii_hits,
        "warnings": warnings,
        "archive": archive_meta,
        "compile_check": compile_status,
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
