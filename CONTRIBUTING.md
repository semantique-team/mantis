# Contributing to MANTIS

Thank you for contributing. MANTIS is intentionally small, explicit, zero-dependency, and grounded in verified evidence from real local AI model work.

## Core Principles

- **Evidence over theory:** every rule must trace back to a real failure mode, measured metric, or reproducible engineering hazard. Never invent numbers, flags, or tool paths.
- **Zero third-party dependencies:** helper scripts must use Python 3.10+ standard library only; `install.sh` must remain POSIX `sh`.
- **Self-contained skills:** never import from another skill's `scripts/`. Copying a single `skills/<skill-id>/` directory into another project must keep working standalone.
- **Concise, imperative voice:** no hype, no filler. Keep each `SKILL.md` body (excluding frontmatter) ≤ 100 lines and move detail, tables, and command cookbooks to `references/`.

## Making a Change

1. Read [AGENTS.md](AGENTS.md) for layout, frontmatter, and required sections (`## When to use`, `## Workflow`, `## Stop rules`, `## Handoff`).
2. When adding, renaming, or removing a skill, keep these in sync:
   - `skills/<skill-id>/SKILL.md` (`name` matches directory name, lowercase kebab-case)
   - `README.md` skills roster table
   - `docs/lifecycle-playbook.md`
   - `tests/test_skills_schema.py` (`EXPECTED_SKILLS`)
3. Add or update unit tests in `tests/test_scripts.py` for any script or installer change, covering both pass and fail/exit-`2` cases.
4. Use conventional commit messages (`feat: ...`, `fix: ...`, `docs: ...`, `test: ...`, `ci: ...`).

## Validation

Run these before opening a pull request:

```sh
python3 -m unittest discover -s tests -v
sh -n install.sh
```

## Pull Requests

- Keep PRs focused on one logical change.
- Describe *what real problem* the rule, fix, or script addresses and include exact validation output.
- New scripts should follow the uniform exit-code contract (`0` pass/ok, `1` invalid input/schema/ID mismatch, `2` gate or check failed).

## License

By contributing, you agree that your contributions will be licensed under [Apache-2.0](LICENSE).
