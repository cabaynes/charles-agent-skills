#!/usr/bin/env bash
#
# snapshot.sh — refresh the public repo from local skills with sanitization.
#
# Source of truth: ~/.claude/skills/<name>/  (Charles's local, daily-use copies)
# Target:          this repo's claude/<name>/  (sanitized public snapshot)
#
# Copies skill-dict and grill-me. The other five are NOT copied — each has a
# parameterized public fork that is
# maintained BY HAND, because the local version encodes setup this repo's users don't have:
#
#   /pickup      — local version calls the maintainer's own workspace scripts (CLAUDE.md budget,
#                  memory-index rebuilder) and a private task-planner add-on; the public version
#                  uses plain checks any setup has. (Auto-copied until 2026-12-18.)
#   /newproject  — local version hardcodes one workspace layout; public version is parameterized.
#   /openthreads — local version names the maintainer's own projects, section headings, and
#                  personal task manager as worked examples; the public version keeps them generic.
#   /takenotes   — local version assumes a canonical shared-memory store with symlinks fanned
#                  into every project, plus a sync script to rebuild them. The public version
#                  treats that as an optional pattern it DETECTS (Step 1c looks for symlinks)
#                  rather than a requirement, so it works on a plain single-project setup.
#   /putdown     — the public version must degrade gracefully when /takenotes is absent
#                  ("if installed, invoke it; otherwise do this inline"). The local version
#                  invokes it unconditionally, because locally it is always installed.
#                  Auto-copying would silently delete that fallback and break standalone installs.
#
# These five are still SANITIZED and residue-checked below (sanitization is idempotent, so
# running it over an already-clean hand-maintained file is a harmless no-op) — they are just
# never overwritten from ~/.claude/skills/.
#
# Run from anywhere; resolves its own location.
#
# Drift check (no copying):  scripts/snapshot.sh --check
#   Auto-copied skills: diffs the sanitized local copy against the public one.
#   Hand-maintained forks: diffs the local copy against the BASELINE saved the last time it was
#   ported (kept outside the repo, in ~/.claude/skills-publish-baseline/, because the local copy
#   is personal). Exits 1 when anything local is unpublished, so a release can't skip it.
# After porting a fork's local changes by hand:  scripts/snapshot.sh --mark <skill>...
#   saves the local copy as that fork's new baseline.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCAL_SKILLS="${HOME}/.claude/skills"
PUBLIC_SKILLS="${REPO_DIR}/claude"
BASELINE_DIR="${HOME}/.claude/skills-publish-baseline"
FORKS=(pickup putdown takenotes openthreads newproject)

# Every local file a fork is built from (relative to ~/.claude/skills/).
fork_files() {
  case "$1" in
    openthreads) echo "openthreads/SKILL.md openthreads/planner.md" ;;
    *)           echo "$1/SKILL.md" ;;
  esac
}

sanitize() {  # sanitize the given files in place (rules explained in step 3 below)
  for f in "$@"; do
    sed -i '' -e 's|-Users-charles-CLAUDE|<project-slug>|g' \
      -e 's|/Users/charles/CLAUDE/skills-library/|~/skills-library/|g' \
      -e 's|/Users/charles/CLAUDE/skills-library|~/skills-library|g' \
      -e 's|/Users/charles/CLAUDE/|<workspace-root>/|g' -e 's|/Users/charles/CLAUDE|<workspace-root>|g' \
      -e 's|/Users/charles/.claude/|~/.claude/|g' -e 's|/Users/charles/.claude|~/.claude|g' \
      -e 's|/Users/charles/|~/|g' -e 's|/Users/charles|~|g' \
      -e "s|Charles's|your|g" -e 's|Charles |you |g' -e 's|Charles$|you|g' \
      -e 's|Charles\.|you.|g' -e 's|Charles,|you,|g' "$f"
  done
}

if [ "${1:-}" = "--mark" ]; then
  shift
  [ "$#" -gt 0 ] || { echo "usage: $0 --mark <skill>..." >&2; exit 2; }
  for skill in "$@"; do
    case " ${FORKS[*]} " in *" $skill "*) ;; *) echo "$skill is not a hand-maintained fork (${FORKS[*]})" >&2; exit 2 ;; esac
    for rel in $(fork_files "$skill"); do
      mkdir -p "${BASELINE_DIR}/$(dirname "$rel")"
      cp "${LOCAL_SKILLS}/${rel}" "${BASELINE_DIR}/${rel}"
    done
    echo "baseline saved for ${skill} ($(date +%F))"
  done
  exit 0
fi

if [ "${1:-}" = "--check" ]; then
  DRIFT=0
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "Auto-copied skills (sanitized local vs public):"
  for pair in "grill-me/SKILL.md:grill-me/SKILL.md" \
              "skill-dict/SKILL.md:skill-dict/SKILL.md" \
              $(cd "${LOCAL_SKILLS}" && for r in skill-dict/references/*.md; do echo "$r:$r"; done); do
    rel_local="${pair%%:*}"; rel_public="${pair##*:}"
    mkdir -p "$TMP/$(dirname "$rel_local")"
    cp "${LOCAL_SKILLS}/${rel_local}" "$TMP/${rel_local}"
    sanitize "$TMP/${rel_local}"
    if ! cmp -s "$TMP/${rel_local}" "${PUBLIC_SKILLS}/${rel_public}"; then
      echo "  UNPUBLISHED  ${rel_local}  ($(diff "${PUBLIC_SKILLS}/${rel_public}" "$TMP/${rel_local}" | grep -c '^[<>]') changed lines; run snapshot.sh to publish)"
      DRIFT=1
    else
      echo "  ok           ${rel_local}"
    fi
  done
  echo "Hand-maintained forks (local vs baseline saved at last port):"
  for skill in "${FORKS[@]}"; do
    for rel in $(fork_files "$skill"); do
      if [ ! -f "${BASELINE_DIR}/${rel}" ]; then
        echo "  NO BASELINE  ${rel}  (review local vs public by hand, port, then: snapshot.sh --mark ${skill})"
        DRIFT=1
      elif ! cmp -s "${BASELINE_DIR}/${rel}" "${LOCAL_SKILLS}/${rel}"; then
        echo "  UNPUBLISHED  ${rel}  ($(diff "${BASELINE_DIR}/${rel}" "${LOCAL_SKILLS}/${rel}" | grep -c '^[<>]') changed lines since $(stat -f %Sm -t %F "${BASELINE_DIR}/${rel}"))"
        echo "               see: diff ${BASELINE_DIR/#$HOME/~}/${rel} ~/.claude/skills/${rel}"
        DRIFT=1
      else
        echo "  ok           ${rel}"
      fi
    done
  done
  lb_diff="$(diff -rq -x __pycache__ -x test_sessions.py "${PUBLIC_SKILLS}/session-continuity/lookback" "${LOCAL_SKILLS}/lookback" 2>&1 || true)"
  ns="putdown/scripts/name_session.py"
  echo "${ns} (canonical here; the local install is a copy):"
  if cmp -s "${PUBLIC_SKILLS}/session-continuity/${ns}" "${LOCAL_SKILLS}/${ns}"; then echo "  ok"; else echo "  DIFFERS or missing locally"; DRIFT=1; fi
  echo "lookback (canonical here; the local install is a copy):"
  if [ -n "$lb_diff" ]; then echo "$lb_diff" | sed 's/^/  DIFFERS      /'; DRIFT=1; else echo "  ok"; fi
  [ "$DRIFT" -eq 0 ] && echo "No unpublished local changes." || echo "Unpublished local changes above: port or publish them before releasing."
  exit "$DRIFT"
fi

echo "Refreshing public snapshot in ${PUBLIC_SKILLS}/ from ${LOCAL_SKILLS}/"

# --- 1. pickup, putdown, takenotes, openthreads, newproject are hand-maintained forks — see header ---
echo "  • SKIPPING pickup + putdown + takenotes + openthreads + newproject (hand-maintained public forks; check them with --check)"

# --- 2. Copy skill-dict (including references/) ---
echo "  • copying skill-dict + references/"
mkdir -p "${PUBLIC_SKILLS}/skill-dict/references"
cp "${LOCAL_SKILLS}/skill-dict/SKILL.md" "${PUBLIC_SKILLS}/skill-dict/SKILL.md"
cp "${LOCAL_SKILLS}/skill-dict/references/"*.md "${PUBLIC_SKILLS}/skill-dict/references/"

# --- 2b. Copy grill-me (local canonical is a symlink into ~/CLAUDE/skills-library; cp follows it) ---
echo "  • copying grill-me"
mkdir -p "${PUBLIC_SKILLS}/grill-me"
cp "${LOCAL_SKILLS}/grill-me/SKILL.md" "${PUBLIC_SKILLS}/grill-me/SKILL.md"

# --- 3. Apply sanitization to every copied *.md file ---
# Order matters: do longer/more-specific patterns BEFORE shorter ones.
echo "  • sanitizing personal paths and names"

SANITIZE_TARGETS=(
  "${PUBLIC_SKILLS}/session-continuity/putdown/SKILL.md"
  "${PUBLIC_SKILLS}/session-continuity/pickup/SKILL.md"
  "${PUBLIC_SKILLS}/session-continuity/takenotes/SKILL.md"
  "${PUBLIC_SKILLS}/session-continuity/openthreads/SKILL.md"
  "${PUBLIC_SKILLS}/skill-dict/SKILL.md"
  "${PUBLIC_SKILLS}/skill-dict/references/sync.md"
  "${PUBLIC_SKILLS}/skill-dict/references/check-updates.md"
  "${PUBLIC_SKILLS}/skill-dict/references/add.md"
  "${PUBLIC_SKILLS}/grill-me/SKILL.md"
)

sanitize "${SANITIZE_TARGETS[@]}"

# --- 4. Guard against sanitization residue ---
# The sed rules above convert "Charles" / "Charles's" → "you" / "your", which only
# reads correctly when the source uses possessives or second person. A source line
# written in third-person subject form (e.g. "Charles maintains ... he's installed")
# sanitizes to broken text ("you maintains ... he's installed"): sed can't fix verb
# agreement, and bare pronouns (he/his/him/he's) referring to the maintainer aren't
# caught by the name rules. Those pronouns almost always travel with such drift, so
# fail loudly on a leaked name or pronoun — drift gets fixed at the source, never
# shipped silently. (The content has no legitimate third-person pronouns; if a future
# skill needs one referring to someone else, narrow this check then.) The same check fails on
# the maintainer's private project names, so worked examples stay generic (my-app, RecipeBox).
echo "  • checking for sanitization residue"
RESIDUE=0
for f in "${SANITIZE_TARGETS[@]}"; do
  if grep -nEi "\bCharles\b|\bhe's\b|\bhis\b|\bhim\b|\bhe\b|jessica|BookmarkSync|\blotto\b|\bSBG\b|FPSpec|\bWedding\b|<workspace-root>/scripts|~/CLAUDE/|scroll-craft|Nate Herk|life-os|\bNotion\b" "$f"; then
    echo "    ↑ residue in ${f#${REPO_DIR}/}" >&2
    RESIDUE=1
  fi
done
if [ "$RESIDUE" -ne 0 ]; then
  echo "" >&2
  echo "ERROR: sanitization residue detected (see matches above)." >&2
  echo "Fix the LOCAL source in ${LOCAL_SKILLS}/ — rewrite third-person subject" >&2
  echo "references (\"Charles maintains\", \"he's installed\") as possessives" >&2
  echo "(\"Charles's\") or second person (\"You maintain\"), then re-run." >&2
  exit 1
fi

echo ""
echo "Done. Verify with:"
echo "  grep -rE '/Users/charles|Charles' ${PUBLIC_SKILLS}/  || echo OK"
