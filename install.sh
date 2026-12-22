#!/bin/sh
set -eu

# MANTIS multi-agent skill installer (POSIX sh, zero dependencies).
# Installs skills/<skill-id>/ directories into OpenCode, Claude Code,
# Antigravity, Codex, or a custom destination via symlink or copy.

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SKILLS_SRC="$SCRIPT_DIR/skills"

TARGET=""
SCOPE="project"
MODE="symlink"
SINGLE_SKILL=""
DEST_OVERRIDE=""
FORCE=0
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [OPTIONS]

Install MANTIS skills into an agent's skills directory.

Options:
  --target TARGET   opencode | claude | antigravity | codex | all
                    (required unless --dest is specified)
  --scope SCOPE     project | global (default: project)
  --mode MODE       symlink | copy (default: symlink)
  --skill ID        Install only one skill directory (e.g. pre-register-gates)
  --dest PATH       Explicit destination directory (overrides --target/--scope)
  --force           Replace existing skill directories/symlinks at destination
  --dry-run         Print actions without modifying the filesystem
  -h, --help        Show this help message

Default destination paths:
  opencode:     project=.opencode/skills   global=~/.config/opencode/skills
  claude:       project=.claude/skills     global=~/.claude/skills
  antigravity:  project=.agents/skills     global=~/.gemini/config/skills
  codex:        project=.agents/skills     global=~/.agents/skills
EOF
}

die() {
  printf 'error: %s\n' "$1" >&2
  exit 1
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --target)
      [ "$#" -ge 2 ] || die "--target requires a value"
      TARGET="$2"
      shift 2
      ;;
    --scope)
      [ "$#" -ge 2 ] || die "--scope requires a value"
      SCOPE="$2"
      shift 2
      ;;
    --mode)
      [ "$#" -ge 2 ] || die "--mode requires a value"
      MODE="$2"
      shift 2
      ;;
    --skill)
      [ "$#" -ge 2 ] || die "--skill requires a value"
      SINGLE_SKILL="$2"
      shift 2
      ;;
    --dest)
      [ "$#" -ge 2 ] || die "--dest requires a value"
      DEST_OVERRIDE="$2"
      shift 2
      ;;
    --force)
      FORCE=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      die "unknown option: $1 (see --help)"
      ;;
  esac
done

case "$SCOPE" in
  project|global) ;;
  *) die "invalid --scope '$SCOPE' (expected project or global)" ;;
esac

case "$MODE" in
  symlink|copy) ;;
  *) die "invalid --mode '$MODE' (expected symlink or copy)" ;;
esac

[ -d "$SKILLS_SRC" ] || die "skills source directory not found: $SKILLS_SRC"

if [ -n "$SINGLE_SKILL" ]; then
  [ -d "$SKILLS_SRC/$SINGLE_SKILL" ] || die "skill not found: $SINGLE_SKILL"
  SKILL_LIST="$SINGLE_SKILL"
else
  SKILL_LIST=""
  for d in "$SKILLS_SRC"/*; do
    [ -d "$d" ] || continue
    name=$(basename "$d")
    SKILL_LIST="${SKILL_LIST:+$SKILL_LIST }$name"
  done
fi

[ -n "$SKILL_LIST" ] || die "no skills found under $SKILLS_SRC"

resolve_dest() {
  client="$1"
  if [ "$SCOPE" = "project" ]; then
    case "$client" in
      opencode)    printf '%s\n' ".opencode/skills" ;;
      claude)      printf '%s\n' ".claude/skills" ;;
      antigravity) printf '%s\n' ".agents/skills" ;;
      codex)       printf '%s\n' ".agents/skills" ;;
      *) die "invalid --target '$client'" ;;
    esac
  else
    case "$client" in
      opencode)    printf '%s\n' "$HOME/.config/opencode/skills" ;;
      claude)      printf '%s\n' "$HOME/.claude/skills" ;;
      antigravity) printf '%s\n' "$HOME/.gemini/config/skills" ;;
      codex)       printf '%s\n' "$HOME/.agents/skills" ;;
      *) die "invalid --target '$client'" ;;
    esac
  fi
}

DEST_LIST=""
add_dest() {
  candidate="$1"
  # Deduplicate (e.g. antigravity and codex both use .agents/skills in project scope).
  case " $DEST_LIST " in
    *" $candidate "*) return 0 ;;
  esac
  DEST_LIST="${DEST_LIST:+$DEST_LIST }$candidate"
}

if [ -n "$DEST_OVERRIDE" ]; then
  add_dest "$DEST_OVERRIDE"
else
  [ -n "$TARGET" ] || die "either --target or --dest is required (see --help)"
  case "$TARGET" in
    all)
      add_dest "$(resolve_dest opencode)"
      add_dest "$(resolve_dest claude)"
      add_dest "$(resolve_dest antigravity)"
      add_dest "$(resolve_dest codex)"
      ;;
    opencode|claude|antigravity|codex)
      add_dest "$(resolve_dest "$TARGET")"
      ;;
    *)
      die "invalid --target '$TARGET' (expected opencode, claude, antigravity, codex, or all)"
      ;;
  esac
fi

install_one() {
  src="$1"
  dst="$2"
  dst_parent=$(dirname -- "$dst")

  if [ -e "$dst" ] || [ -L "$dst" ]; then
    if [ "$FORCE" -ne 1 ]; then
      printf 'skip (exists, use --force to replace): %s\n' "$dst"
      return 0
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      printf '[dry-run] rm -rf %s\n' "$dst"
    else
      rm -rf -- "$dst"
    fi
  fi

  if [ "$DRY_RUN" -eq 1 ]; then
    printf '[dry-run] mkdir -p %s\n' "$dst_parent"
    if [ "$MODE" = "symlink" ]; then
      printf '[dry-run] ln -s %s %s\n' "$src" "$dst"
    else
      printf '[dry-run] cp -R %s %s\n' "$src" "$dst"
    fi
    return 0
  fi

  mkdir -p -- "$dst_parent"
  if [ "$MODE" = "symlink" ]; then
    ln -s -- "$src" "$dst"
  else
    cp -R -- "$src" "$dst"
  fi
  printf 'installed (%s): %s -> %s\n' "$MODE" "$dst" "$src"
}

for dest in $DEST_LIST; do
  for skill in $SKILL_LIST; do
    install_one "$SKILLS_SRC/$skill" "$dest/$skill"
  done
done
