"""Schema, length-budget, link integrity, and roster checks for MANTIS skills."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
README_PATH = ROOT / "README.md"
DOCS_DIR = ROOT / "docs"

KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
REQUIRED_SECTIONS = ("## When to use", "## Workflow", "## Stop rules", "## Handoff")
EXPECTED_SKILLS = {
    "problem-scoping-and-budget",
    "dataset-hygiene-and-leakage",
    "pre-register-gates",
    "local-training-apple-silicon",
    "colab-agent-training",
    "calibration-and-evaluation",
    "quantization-and-runtime-parity",
    "experiment-log-and-model-card",
    "huggingface-model-release",
    "paper-and-arxiv-release",
}


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening YAML frontmatter delimiter '---'")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("missing closing YAML frontmatter delimiter '---'")
    meta: dict[str, str] = {}
    for line in lines[1:end_idx]:
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"invalid frontmatter line: {line!r}")
        key, _, val = line.partition(":")
        meta[key.strip()] = val.strip().strip("'\"")
    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return meta, body


class SkillsSchemaTest(unittest.TestCase):
    def test_expected_skills_present_and_kebab_case(self) -> None:
        dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
        self.assertEqual(dirs, EXPECTED_SKILLS)
        for name in dirs:
            self.assertRegex(name, KEBAB_RE, f"skill dir {name!r} must be lowercase kebab-case")

    def test_skill_frontmatter_budget_and_sections(self) -> None:
        for skill_dir in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()):
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"missing {skill_md}")
            meta, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            self.assertEqual(set(meta.keys()), {"name", "description"}, f"unexpected keys in {skill_md}")
            self.assertEqual(meta["name"], skill_dir.name, f"name mismatch in {skill_md}")
            self.assertTrue(meta["description"].startswith("Use "), f"description should start with 'Use ' in {skill_md}")
            body_lines = body.splitlines()
            self.assertLessEqual(
                len(body_lines),
                100,
                f"{skill_md} body has {len(body_lines)} lines (limit 100)",
            )
            for heading in REQUIRED_SECTIONS:
                self.assertIn(heading, body, f"missing {heading!r} in {skill_md}")

    def test_relative_links_resolve(self) -> None:
        md_files = list(SKILLS_DIR.rglob("*.md")) + [README_PATH] + [
            p for p in DOCS_DIR.rglob("*.md") if "superpowers" not in p.parts
        ]
        for md_path in md_files:
            content = md_path.read_text(encoding="utf-8")
            for target in LINK_RE.findall(content):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                rel = target.split("#", 1)[0]
                if not rel:
                    continue
                resolved = (md_path.parent / rel).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"broken relative link {target!r} in {md_path.relative_to(ROOT)}",
                )

    def test_readme_roster_matches_skills_dir(self) -> None:
        readme = README_PATH.read_text(encoding="utf-8")
        roster_section = readme.split("## Skills Roster", 1)[1].split("\n---\n", 1)[0]
        found = set(re.findall(r"\|\s*\d+[a-z]?\s*\|\s*`([^`]+)`\s*\|", roster_section))
        dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
        self.assertEqual(found, dirs)

    def test_optional_stages_labeled_in_playbook_and_readme(self) -> None:
        playbook = (DOCS_DIR / "lifecycle-playbook.md").read_text(encoding="utf-8")
        self.assertIn("Stage 7  huggingface-model-release         [OPTIONAL]", playbook)
        self.assertIn("Stage 8  paper-and-arxiv-release           [OPTIONAL]", playbook)
        self.assertIn("Skip Stage 8", playbook)
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn("| `huggingface-model-release` | Optional |", readme)
        self.assertIn("| `paper-and-arxiv-release` | Optional |", readme)

    def test_scripts_do_not_import_across_skills(self) -> None:
        for script in SKILLS_DIR.rglob("*.py"):
            text = script.read_text(encoding="utf-8")
            self.assertNotIn("skills.", text, f"cross-skill import reference in {script}")


if __name__ == "__main__":
    unittest.main()
