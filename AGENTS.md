# AGENTS.md — MANTIS

Guidance for coding agents working in this repository. Keep MANTIS small,
explicit, zero-dependency, and grounded in verified evidence.

## What this is

**MANTIS** is an open-source collection of 10 modular agent skills (8 core
lifecycle stages + 2 optional publishing stages) for scoping, training,
calibrating, evaluating, quantizing, documenting, and optionally releasing
small local AI models.

- Skills follow the Agent Skills standard (`skills/<skill-id>/SKILL.md`),
  compatible with OpenCode, Claude Code, Antigravity, and Codex.
- Supporting scripts use Python 3.10+ standard library only (zero third-party
  dependencies, no cross-skill imports).
- Installer `install.sh` uses POSIX `sh`.

## Git policy (strict)

- **Never run `git commit`, `git push`, tag creation, or history rewriting
  unless the user explicitly asks in the current conversation.**
- At the end of a task, report `git status` and validation output, then wait
  for explicit approval before committing or pushing.
- Use conventional commits (`feat: ...`, `fix: ...`, `docs: ...`, `test: ...`)
  when commits are approved.

## Repository layout

| Path | Purpose |
| --- | --- |
| `skills/<skill-id>/SKILL.md` | One focused skill (directory name = `name` field) |
| `skills/<skill-id>/references/` | Detailed checklists, profiles, and evidence |
| `skills/<skill-id>/templates/` | Copyable Markdown/YAML/CFF templates |
| `skills/<skill-id>/scripts/` | Standalone Python 3.10+ stdlib CLI helpers |
| `docs/lifecycle-playbook.md` | End-to-end Stage 0–8 guide (Stages 7–8 optional) |
| `docs/case-studies.md` | Verified rule → ANT/Moth/factory evidence map |
| `install.sh` | Multi-agent POSIX `sh` installer (symlink/copy) |
| `tests/` | Stdlib `unittest` checks for schema, links, scripts |

## Authoring conventions

- **Frontmatter:** only `name` (exact match to lowercase kebab-case directory
  name) and `description` (non-empty, trigger-oriented: `"Use when..."`).
- **Length:** keep each `SKILL.md` body (excluding frontmatter) ≤ 100 lines.
  Move detail, tables, and command cookbooks to `references/`.
- **Required sections:** `## When to use`, `## Workflow`, `## Stop rules`,
  `## Handoff` (`Requires`, `Produces`, `Next`, `On failure`).
- **Self-containment:** never import from another skill's `scripts/` or add
  third-party packages. Copying one `skills/<id>/` folder must work standalone.
- **Voice:** imperative, concrete, no hype, no filler. Cite only verified
  metrics and artifacts; never invent numbers, flags, or paths.
- **Language:** English across all repository files.

## Validation commands

Run these before finishing any edit:

```sh
python3 -m unittest discover -s tests -v
sh -n install.sh
```

When adding, renaming, or removing a skill, keep `README.md`,
`docs/lifecycle-playbook.md`, and `tests/test_skills_schema.py` in sync.
