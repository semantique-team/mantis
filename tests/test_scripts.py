"""Unit tests (stdlib unittest) for all eight MANTIS micro-scripts and install.sh."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {
    "leakage_audit": ROOT / "skills/dataset-hygiene-and-leakage/scripts/leakage_audit.py",
    "bootstrap_ci": ROOT / "skills/pre-register-gates/scripts/bootstrap_ci.py",
    "atomic_io": ROOT / "skills/local-training-apple-silicon/scripts/atomic_io.py",
    "snapshot_manifest": ROOT / "skills/colab-agent-training/scripts/snapshot_manifest.py",
    "ece_calibration": ROOT / "skills/calibration-and-evaluation/scripts/ece_calibration.py",
    "compare_quant_gate": ROOT / "skills/quantization-and-runtime-parity/scripts/compare_quant_gate.py",
    "verify_hf_stage": ROOT / "skills/huggingface-model-release/scripts/verify_hf_stage.py",
    "check_arxiv_bundle": ROOT / "skills/paper-and-arxiv-release/scripts/check_arxiv_bundle.py",
}


def run_py(key: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPTS[key]), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LeakageAuditTest(unittest.TestCase):
    def test_clean_and_exact_and_spans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            corpus = write_jsonl(
                t / "corpus.jsonl",
                [
                    {"id": "c1", "text": "we run a quick sync after lunch today"},
                    {"id": "c2", "text": "alpha beta gamma delta epsilon"},
                ],
            )
            clean = write_jsonl(
                t / "clean.jsonl",
                [{"id": "e1", "text": "completely unseen sentence about weather", "en_spans": [[1, 2]]}],
            )
            res = run_py("leakage_audit", "--corpus", str(corpus), "--set", f"clean={clean}", "--spans-field", "en_spans", "--fail-on-exact")
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["sets"]["clean"]["exact_matches"], 0)
            self.assertEqual(data["sets"]["clean"]["spans"]["all"]["zero"], 1)

            leaked = write_jsonl(
                t / "leaked.jsonl",
                [{"id": "e2", "text": "We run a quick sync, after lunch today!", "en_spans": [[3, 5]]}],
            )
            res2 = run_py("leakage_audit", "--corpus", str(corpus), "--set", f"dev={leaked}", "--spans-field", "en_spans", "--fail-on-exact")
            self.assertEqual(res2.returncode, 2)
            d2 = json.loads(res2.stdout)
            self.assertEqual(d2["sets"]["dev"]["exact_matches"], 1)
            self.assertEqual(d2["sets"]["dev"]["spans"]["multiword"]["one"], 1)

            res3 = run_py("leakage_audit", "--corpus", str(corpus), "--set", f"dev={leaked}", "--fail-on-ngram-share", "0.5")
            self.assertEqual(res3.returncode, 2)


class BootstrapCITest(unittest.TestCase):
    def test_ratio_seed_mean_and_veto_and_id_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            ref = write_jsonl(
                t / "ref.jsonl",
                [{"id": f"u{i}", "num": 5, "den": 10} for i in range(20)],
            )
            s0 = write_jsonl(
                t / "s0.jsonl",
                [{"id": f"u{i}", "num": 3, "den": 10} for i in range(20)],
            )
            s1 = write_jsonl(
                t / "s1.jsonl",
                [{"id": f"u{i}", "num": 4, "den": 10} for i in range(20)],
            )
            ok = run_py(
                "bootstrap_ci",
                "--mode", "ratio", "--direction", "lower", "--min-delta", "0.1",
                "--ref", str(ref), "--cand-seed", str(s0), "--cand-seed", str(s1),
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            report = json.loads(ok.stdout)
            self.assertEqual(report["statistic"], "seed_mean")
            self.assertAlmostEqual(report["delta"], -0.15, places=5)

            # Worse candidate fails veto.
            worse = write_jsonl(
                t / "worse.jsonl",
                [{"id": f"u{i}", "num": 8, "den": 10} for i in range(20)],
            )
            fail = run_py(
                "bootstrap_ci",
                "--mode", "ratio", "--direction", "lower", "--veto",
                "--ref", str(ref), "--cand", str(worse),
            )
            self.assertEqual(fail.returncode, 2)

            # Mismatched IDs exit 1.
            bad = write_jsonl(t / "bad.jsonl", [{"id": "other", "num": 1, "den": 10}])
            mismatch = run_py(
                "bootstrap_ci",
                "--mode", "ratio", "--direction", "lower",
                "--ref", str(ref), "--cand", str(bad),
            )
            self.assertEqual(mismatch.returncode, 1)


class AtomicIOTest(unittest.TestCase):
    def test_atomic_write_and_manifest_tamper(self) -> None:
        spec = importlib.util.spec_from_file_location("atomic_io", SCRIPTS["atomic_io"])
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            f1 = mod.atomic_write_bytes(t / "weights.bin", b"abc123")
            f2 = mod.atomic_write_json(t / "state.json", {"step": 10})
            manifest_path = t / "manifest.json"
            mod.write_checkpoint_manifest(manifest_path, step=10, seed=0, files=[f1, f2])
            self.assertEqual(run_py("atomic_io", "verify-manifest", str(manifest_path)).returncode, 0)

            f1.write_bytes(b"corrupt")
            tampered = run_py("atomic_io", "verify-manifest", str(manifest_path))
            self.assertEqual(tampered.returncode, 2)
            self.assertFalse(json.loads(tampered.stdout)["passed"])

    def test_windows_replace_retries_transient_permission_error(self) -> None:
        spec = importlib.util.spec_from_file_location("atomic_io", SCRIPTS["atomic_io"])
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            src = t / "tmp.bin"
            dst = t / "final.bin"
            src.write_bytes(b"ok")
            calls = {"n": 0}
            real_replace = mod.os.replace

            def flaky_replace(a: str, b: str) -> None:
                calls["n"] += 1
                if calls["n"] < 3:
                    raise PermissionError("simulated Windows sharing violation")
                real_replace(a, b)

            with (
                mock.patch.object(mod.os, "name", "nt"),
                mock.patch.object(mod.os, "replace", side_effect=flaky_replace),
                mock.patch.object(mod.time, "sleep") as sleep_mock,
            ):
                mod._replace_with_retry(src, dst)

            self.assertEqual(calls["n"], 3)
            self.assertEqual(sleep_mock.call_count, 2)
            self.assertEqual(dst.read_bytes(), b"ok")


class SnapshotManifestTest(unittest.TestCase):
    def test_excludes_pack_and_secret_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "train.py").write_text("print('hi')\n", encoding="utf-8")
            (t / ".env.example").write_text("FOO=bar\n", encoding="utf-8")
            (t / "runs").mkdir()
            (t / "runs" / "big.pt").write_bytes(b"0" * 32)
            (t / "notes.tmp").write_text("ok", encoding="utf-8")

            manifest = t / "out" / "manifest.json"
            archive = t / "out" / "snap.tar.gz"
            res = run_py(
                "snapshot_manifest",
                "--root", str(t), "--out", str(manifest), "--pack", str(archive),
                "--exclude", "out/**",
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            data = json.loads(manifest.read_text(encoding="utf-8"))
            paths = [f["path"] for f in data["files"]]
            self.assertIn("train.py", paths)
            self.assertIn(".env.example", paths)
            self.assertNotIn("runs/big.pt", paths)
            with tarfile.open(archive, "r:gz") as tar:
                self.assertEqual(sorted(tar.getnames()), sorted(paths))

            # Adding .env triggers fail-closed exit 2.
            (t / ".env").write_text("SECRET=1\n", encoding="utf-8")
            blocked = run_py(
                "snapshot_manifest",
                "--root", str(t), "--out", str(manifest), "--exclude", "out/**",
            )
            self.assertEqual(blocked.returncode, 2)

            allowed = run_py(
                "snapshot_manifest",
                "--root", str(t), "--out", str(manifest), "--exclude", "out/**",
                "--allow-pattern", ".env",
            )
            self.assertEqual(allowed.returncode, 0, allowed.stderr)


class ECECalibrationTest(unittest.TestCase):
    def test_variable_candidates_temperature_scaling_and_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            # Overconfident logits with mixed errors and variable candidate counts.
            rows = []
            for i in range(10):
                rows.append({"logits": [8.0, 0.0], "label": 0, "group": "a"})
            for i in range(5):
                rows.append({"logits": [6.0, 0.0, -1.0], "label": 1, "group": "b"})
            val_path = write_jsonl(t / "val.jsonl", rows)

            raw = run_py("ece_calibration", "--input", str(val_path))
            self.assertEqual(raw.returncode, 0, raw.stderr)
            r_raw = json.loads(raw.stdout)

            fitted = run_py(
                "ece_calibration",
                "--input", str(val_path), "--fit-temperature",
                "--target-risk", "0.5", "--coverage", "0.5",
            )
            self.assertEqual(fitted.returncode, 0, fitted.stderr)
            r_fit = json.loads(fitted.stdout)
            self.assertGreater(r_fit["temperature"], 1.0)
            self.assertLess(r_fit["nll"], r_raw["nll"])
            self.assertIn("a", r_fit["groups"])
            self.assertIn("b", r_fit["groups"])
            self.assertIn("0.5000", r_fit["accuracy_at_coverage"])

            applied = run_py(
                "ece_calibration",
                "--input", str(val_path), "--temperature", str(r_fit["temperature"]),
            )
            self.assertEqual(applied.returncode, 0, applied.stderr)
            self.assertAlmostEqual(json.loads(applied.stdout)["nll"], r_fit["nll"], places=4)

            bad = write_jsonl(t / "bad.jsonl", [{"logits": [1.0], "label": 0}])
            self.assertEqual(run_py("ece_calibration", "--input", str(bad)).returncode, 1)


class CompareQuantGateTest(unittest.TestCase):
    def test_pass_nan_zero_drop_ece_bytes_and_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            ref = write_jsonl(
                t / "ref.jsonl",
                [
                    {"id": "1", "label": 0, "probs": [0.9, 0.1]},
                    {"id": "2", "label": 1, "probs": [0.2, 0.8]},
                ],
            )
            cand_ok = write_jsonl(
                t / "ok.jsonl",
                [
                    {"id": "1", "label": 0, "probs": [0.89, 0.11]},
                    {"id": "2", "label": 1, "probs": [0.21, 0.79]},
                ],
            )
            bundle = t / "bundle"
            bundle.mkdir()
            (bundle / "model.onnx").write_bytes(b"x" * 100)
            ok = run_py(
                "compare_quant_gate",
                "--ref", str(ref), "--cand", str(cand_ok),
                "--bundle-dir", str(bundle), "--max-bytes", "200",
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)

            # Byte budget overflow.
            over = run_py(
                "compare_quant_gate",
                "--ref", str(ref), "--cand", str(cand_ok),
                "--bundle-dir", str(bundle), "--max-bytes", "50",
            )
            self.assertEqual(over.returncode, 2)

            # All-zero probability vector (Metal 8-bit breakdown).
            zeros = write_jsonl(
                t / "zeros.jsonl",
                [
                    {"id": "1", "label": 0, "probs": [0.0, 0.0]},
                    {"id": "2", "label": 1, "probs": [0.2, 0.8]},
                ],
            )
            zres = run_py("compare_quant_gate", "--ref", str(ref), "--cand", str(zeros))
            self.assertEqual(zres.returncode, 2)
            self.assertTrue(json.loads(zres.stdout)["numeric_errors"])

            # NaN probability.
            nan_path = t / "nan.jsonl"
            nan_path.write_text(
                '{"id": "1", "label": 0, "probs": [NaN, 0.1]}\n'
                '{"id": "2", "label": 1, "probs": [0.2, 0.8]}\n',
                encoding="utf-8",
            )
            self.assertEqual(run_py("compare_quant_gate", "--ref", str(ref), "--cand", str(nan_path)).returncode, 2)

            # Accuracy drop + flip.
            flipped = write_jsonl(
                t / "flip.jsonl",
                [
                    {"id": "1", "label": 0, "probs": [0.1, 0.9]},
                    {"id": "2", "label": 1, "probs": [0.2, 0.8]},
                ],
            )
            fres = run_py("compare_quant_gate", "--ref", str(ref), "--cand", str(flipped))
            self.assertEqual(fres.returncode, 2)
            self.assertEqual(json.loads(fres.stdout)["flips"]["count"], 1)

            # Lower-is-better score mode.
            sref = write_jsonl(t / "sref.jsonl", [{"id": "1", "wer": 0.20}, {"id": "2", "wer": 0.30}])
            scand = write_jsonl(t / "scand.jsonl", [{"id": "1", "wer": 0.202}, {"id": "2", "wer": 0.302}])
            sres = run_py(
                "compare_quant_gate",
                "--ref", str(sref), "--cand", str(scand),
                "--score-field", "wer", "--direction", "lower", "--max-metric-drop", "0.005",
            )
            self.assertEqual(sres.returncode, 0, sres.stderr)

            # ID mismatch -> exit 1.
            bad_id = write_jsonl(t / "bad_id.jsonl", [{"id": "99", "label": 0, "probs": [0.9, 0.1]}])
            self.assertEqual(run_py("compare_quant_gate", "--ref", str(ref), "--cand", str(bad_id)).returncode, 1)


class VerifyHFStageTest(unittest.TestCase):
    def test_valid_drift_version_notice_bytes_and_secret(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            rel = t / "release"
            rel.mkdir()
            w = rel / "model.onnx"
            n = rel / "NOTICE"
            w.write_bytes(b"weights")
            n.write_text("Apache-2.0\n", encoding="utf-8")
            manifest = t / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "version": "1.2.3",
                        "files": {
                            "model.onnx": {"bytes": w.stat().st_size, "sha256": sha256(w)},
                            "NOTICE": {"bytes": n.stat().st_size, "sha256": sha256(n)},
                        },
                    }
                ),
                encoding="utf-8",
            )
            card = t / "MODEL_CARD.md"
            card.write_text("# MyModel (1.2.3)\n", encoding="utf-8")
            self.assertEqual(
                run_py("verify_hf_stage", "--release-dir", str(rel), "--manifest", str(manifest), "--card", str(card), "--max-bytes", "100").returncode,
                0,
            )

            # Wrong version in card.
            card_bad = t / "MODEL_CARD_BAD.md"
            card_bad.write_text("# MyModel (0.9.0)\n", encoding="utf-8")
            self.assertEqual(
                run_py("verify_hf_stage", "--release-dir", str(rel), "--manifest", str(manifest), "--card", str(card_bad)).returncode,
                2,
            )

            # Secret token file.
            (rel / "hf_token.txt").write_text("nope", encoding="utf-8")
            self.assertEqual(
                run_py("verify_hf_stage", "--release-dir", str(rel), "--manifest", str(manifest), "--card", str(card)).returncode,
                2,
            )
            (rel / "hf_token.txt").unlink()

            # Tampered asset hash.
            w.write_bytes(b"tamperd")
            self.assertEqual(
                run_py("verify_hf_stage", "--release-dir", str(rel), "--manifest", str(manifest), "--card", str(card)).returncode,
                2,
            )


class CheckArxivBundleTest(unittest.TestCase):
    def test_pack_missing_bbl_abstract_and_ascii(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "figures").mkdir()
            (t / "figures" / "fig1.pdf").write_bytes(b"%PDF-1.4\n")
            (t / "sections").mkdir()
            (t / "sections" / "intro.tex").write_text("Hello world.\n", encoding="utf-8")
            (t / "refs.bib").write_text("@misc{a, title={A}}\n", encoding="utf-8")
            (t / "main.pdf").write_bytes(b"%PDF-compiled\n")
            (t / "main.tex").write_text(
                "% \\includegraphics{missing_commented}\n"
                "\\includegraphics[width=1\\linewidth]{figures/fig1}\n"
                "\\input{sections/intro}\n"
                "\\bibliography{refs}\n",
                encoding="utf-8",
            )
            abstract_ok = t / "abs_ok.txt"
            abstract_ok.write_text("Short plain text abstract.", encoding="utf-8")
            abstract_long = t / "abs_long.txt"
            abstract_long.write_text("a" * 1921, encoding="utf-8")

            # Missing main.bbl fails on --pack.
            no_bbl = run_py("check_arxiv_bundle", "--paper-dir", str(t), "--pack", str(t / "out.tar.gz"))
            self.assertEqual(no_bbl.returncode, 2)

            (t / "main.bbl").write_text("\\begin{thebibliography}{}\n\\end{thebibliography}\n", encoding="utf-8")
            ok = run_py(
                "check_arxiv_bundle",
                "--paper-dir", str(t),
                "--abstract-file", str(abstract_ok),
                "--strict-ascii",
                "--pack", str(t / "build.tar.gz"),
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            with tarfile.open(t / "build.tar.gz", "r:gz") as tar:
                names = set(tar.getnames())
            self.assertIn("main.tex", names)
            self.assertIn("main.bbl", names)
            self.assertIn("figures/fig1.pdf", names)
            self.assertIn("sections/intro.tex", names)
            self.assertIn("refs.bib", names)
            self.assertNotIn("main.pdf", names)

            # Abstract > 1920 fails.
            too_long = run_py("check_arxiv_bundle", "--paper-dir", str(t), "--abstract-file", str(abstract_long))
            self.assertEqual(too_long.returncode, 2)

            # Non-ASCII warns by default, fails under --strict-ascii.
            (t / "sections" / "intro.tex").write_text("Caffe\u0301 test\n", encoding="utf-8")
            warn = run_py("check_arxiv_bundle", "--paper-dir", str(t))
            self.assertEqual(warn.returncode, 0, warn.stderr)
            self.assertTrue(json.loads(warn.stdout)["warnings"])
            strict = run_py("check_arxiv_bundle", "--paper-dir", str(t), "--strict-ascii")
            self.assertEqual(strict.returncode, 2)


class InstallerTest(unittest.TestCase):
    def test_syntax_dry_run_copy_symlink_and_force_guard(self) -> None:
        installer = ROOT / "install.sh"
        self.assertEqual(subprocess.run(["sh", "-n", str(installer)], check=False).returncode, 0)
        dry = subprocess.run(
            ["sh", str(installer), "--target", "all", "--scope", "project", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        # antigravity & codex share .agents/skills -> should appear once per skill.
        self.assertEqual(dry.stdout.count(".agents/skills/pre-register-gates"), 1)

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            copy_res = subprocess.run(
                ["sh", str(installer), "--dest", str(dest), "--mode", "copy", "--skill", "pre-register-gates"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(copy_res.returncode, 0, copy_res.stderr)
            self.assertTrue((dest / "pre-register-gates" / "SKILL.md").is_file())

            # Skip without --force.
            skip_res = subprocess.run(
                ["sh", str(installer), "--dest", str(dest), "--mode", "symlink", "--skill", "pre-register-gates"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(skip_res.returncode, 0)
            self.assertFalse((dest / "pre-register-gates").is_symlink())

            # Replace with --force.
            force_res = subprocess.run(
                ["sh", str(installer), "--dest", str(dest), "--mode", "symlink", "--skill", "pre-register-gates", "--force"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(force_res.returncode, 0, force_res.stderr)
            self.assertTrue((dest / "pre-register-gates").is_symlink())

    def test_powershell_installer_present_and_optional_dry_run(self) -> None:
        ps_installer = ROOT / "install.ps1"
        self.assertTrue(ps_installer.is_file(), "missing install.ps1")
        text = ps_installer.read_text(encoding="utf-8")
        for flag in ("-Target", "-Scope", "-Mode", "-Skill", "-Dest", "-Force", "-DryRun"):
            self.assertIn(flag, text)
        pwsh = shutil.which("pwsh")
        if pwsh is None:
            return
        dry = subprocess.run(
            [pwsh, "-NoProfile", "-File", str(ps_installer), "-Target", "all", "-Scope", "project", "-DryRun"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(dry.returncode, 0, dry.stderr)
        copy_lines = [ln for ln in dry.stdout.splitlines() if ln.startswith("[dry-run] Copy-Item") and "pre-register-gates" in ln]
        self.assertEqual(len(copy_lines), 3)


if __name__ == "__main__":
    unittest.main()
