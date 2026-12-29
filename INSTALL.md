# Install

Install any combination of the eight skills in this repo. They're all standalone except for the **Session Continuity Loop** (`/pickup` + `/openthreads` + `/lookback` + `/takenotes` + `/putdown`), which always goes in together.

**Using OpenAI Codex?** Skip to [Using OpenAI Codex instead (or as well)](#using-openai-codex-instead-or-as-well); the same install rule applies. Everything between here and that section is for Claude Code, installing from `claude/`.

## Prerequisite

You need Claude Code installed. User-scope skills live at `~/.claude/skills/<name>/SKILL.md` and are auto-discovered on session start.

## 1. The Session Continuity Loop: `/pickup` + `/openthreads` + `/lookback` + `/takenotes` + `/putdown`

These five go together, and they're listed in the order you use them. Start a session with `/pickup`. Use `/openthreads`, `/lookback` and `/takenotes` while you work, as often as you need, then end the session with `/putdown`. `/pickup` reads the handoff files that `/putdown` writes, `/putdown` runs `/takenotes` as its harvest step and `/openthreads` as its reconcile step, and `/pickup` reads the `OPEN-THREADS.md` that `/openthreads` keeps. So one `/putdown` saves the session *state* (for the next session), the session *knowledge* (for good), and the project's *backlog* (until each item is done). `/lookback` reads what those wrote, then searches your past Claude Code and Codex conversations for what they didn't. It needs Python 3 (3.9 or newer; 3.14 reads compressed Codex sessions directly). On Claude Code, also raise `cleanupPeriodDays` in `~/.claude/settings.json`: the default of 30 days deletes old conversations, and lookback can't search what's gone. See [claude/session-continuity/lookback/README.md](claude/session-continuity/lookback/README.md).

One line, works on a fresh machine (clones to a temp folder, copies the five, cleans up):

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/session-continuity/{pickup,openthreads,lookback,takenotes,putdown} ~/.claude/skills/ && rm -rf "$d"
```

Or, if you'd rather keep a clone around (for several units, or to symlink later):

```bash
git clone https://github.com/cabaynes/charles-agent-skills.git
mkdir -p ~/.claude/skills
cp -r charles-agent-skills/claude/session-continuity/{pickup,openthreads,lookback,takenotes,putdown} ~/.claude/skills/
```

That copies all five skill folders into `~/.claude/skills/` in one command. Verify:

```bash
ls ~/.claude/skills/{pickup,openthreads,lookback,takenotes,putdown}/SKILL.md
```

**If one is missing, `/putdown` still works:** without `/takenotes` it says the set is incomplete and falls back to a reduced memory step, with no check of what's already stored; without `/openthreads` it skips the reconcile step and says so. Install the full set to get the real thing. `/takenotes` ("remember this", "save what we learned") and `/openthreads` ("add this to the open threads", "what's still open") can also be run on their own mid-session.

No environment-variable setup required.

**Session names:** `/putdown` and `/pickup` name your session after the work, so you can find it in `/resume`. Both use one script, `putdown/scripts/name_session.py`, so copy the whole `putdown` folder, not just its `SKILL.md`. It needs `python3` (without it, sessions keep their automatic titles and everything else works). No hook or settings change.

**Updating from 0.13.0 or earlier?** Update `pickup` and `putdown` together. Sessions you already have keep their old names; rename one by highlighting it in `/resume` and pressing `Ctrl+R`.

## 2. Optional: `/newproject`

Bootstraps a new project directory with a starter `CLAUDE.md`, memory directory, optional git init, and optional umbrella-file entry.

One line, or with a clone you already have:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/newproject ~/.claude/skills/ && rm -rf "$d"
```

```bash
cp -r charles-agent-skills/claude/newproject ~/.claude/skills/
```

**Configure your workspace directory once** (the skill asks the first time, but setting this in your shell rc skips that step forever):

```bash
# In ~/.zshrc or ~/.bashrc:
export WORKSPACE_DIR=~/CLAUDE   # any path works; the workspace guide uses ~/CLAUDE
```

Optional: if `$WORKSPACE_DIR/scripts/fanout-memory.sh` exists, the skill uses it to symlink universal memory files into each new project. That helper ships in this repo; see section 4. Without it, the skill falls back to plain `mkdir`.

## 3. Optional: `/skill-dict`

Maintain a hand-curated catalog of every Claude Code skill you've installed or authored.

One line, or with a clone you already have:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/skill-dict ~/.claude/skills/ && rm -rf "$d"
```

```bash
cp -r charles-agent-skills/claude/skill-dict ~/.claude/skills/
```

By default, the skill looks for the catalog at `~/skills-library/`. If you want a different path, edit `~/.claude/skills/skill-dict/SKILL.md` and replace the `~/skills-library/` references with your preferred location.

## 4. Optional: the workspace pattern (shared memory across projects)

If you keep more than one project, the [`workspace/`](workspace/) folder turns the skills into one system: an umbrella `CLAUDE.md` at the root, and a memory hub whose universal files (`user_*.md`, `feedback_*.md`) are symlinked into every project. Full walkthrough with copy-and-paste prompts in [workspace/README.md](workspace/README.md); the wider tool stack in [workspace/STACK.md](workspace/STACK.md). The two files it installs:

```bash
mkdir -p ~/CLAUDE/scripts
cp charles-agent-skills/workspace/fanout-memory.sh ~/CLAUDE/scripts/ && chmod +x ~/CLAUDE/scripts/fanout-memory.sh
[ -f ~/CLAUDE/CLAUDE.md ] || cp charles-agent-skills/workspace/CLAUDE.md.template ~/CLAUDE/CLAUDE.md
export WORKSPACE_DIR=~/CLAUDE   # use the SAME value you set in section 2; this guide's examples use ~/CLAUDE
```

Prove the helper works on your machine before relying on it:

```bash
bash charles-agent-skills/workspace/test-fanout.sh
```

## 5. Optional: `/grill-me`

Interrogates a plan or idea instead of building it. Sessions are written to `grill-me-sessions/` in the current directory; add that folder to your project's `.gitignore` if you do not want planning notes committed.

One line, or with a clone you already have:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/grill-me ~/.claude/skills/ && rm -rf "$d"
```

```bash
cp -r charles-agent-skills/claude/grill-me ~/.claude/skills/
```

## Updating a copied install

Run the unit's install line again: `cp -r` into a folder that already exists overwrites the files in it. Files a release removed linger, so for a clean copy remove the old folder first:

```bash
rm -rf ~/.claude/skills/grill-me && d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/grill-me ~/.claude/skills/ && rm -rf "$d"
```

For the loop, remove all five: `rm -rf ~/.claude/skills/{pickup,openthreads,lookback,takenotes,putdown}`. Codex installs live in `~/.agents/skills/` instead; same idea. Symlinked installs (next section) update with `git pull` instead.

## Symlink vs. copy

The instructions above use `cp -r` (copy). The alternative is `ln -s` (symlink) — that way, when you `git pull` to update the repo, the installed skills update too.

**Copy** (default):
- ✓ Independent of the repo after install
- ✗ Updates require re-running `cp`

**Symlink:**
```bash
# Example for the Session Continuity Loop:
for s in openthreads takenotes putdown pickup lookback; do
  ln -s "$(pwd)/charles-agent-skills/claude/session-continuity/$s" ~/.claude/skills/$s
done
```
- ✓ `git pull` updates your installed skills
- ✗ Deleting the repo breaks your installed skills

Pick based on whether you plan to track upstream.

## After install: restart Claude Code

Newly installed skills are discovered when Claude Code starts a new session. In VSCode, **close the Claude Code window (Cmd+W) and open a fresh one**.

> ⚠️ `Cmd+Shift+P → Developer: Reload Window` does **NOT** free Claude Code's context window memory and does NOT reliably refresh the skill registry. Only opening a fresh Claude Code window works.

## Troubleshooting

**Skill doesn't appear in the registry:**
1. Confirm the folder structure: `~/.claude/skills/<name>/SKILL.md` (the `SKILL.md` file must be exactly that name).
2. Confirm the YAML frontmatter is valid (no tabs, no trailing whitespace, all required fields present: `name`, `description`).
3. Open a fresh Claude Code window (not Reload Window).

**Permission prompts every time I invoke a skill:**
Each skill ships with an `allowed-tools` frontmatter field that pre-authorizes the tools it needs. If you're still getting prompts, your Claude Code settings may be overriding this. Check `~/.claude/settings.json` and `~/.claude/settings.local.json` for permission entries that conflict.

**`/putdown` says "no project slug, multi-project parent":**
Pass the slug as an argument: `/putdown <name>`. This happens when your CWD is a parent folder containing multiple projects (e.g. you're in `~/projects/` rather than `~/projects/foo/`).

**`/pickup` can't find a putdown:**
Make sure the putdown files exist at `~/.claude/putdowns/<project-slug>/`. If you're in a different CWD than when you ran `/putdown`, the project slug won't match — see the `/pickup` skill's "no putdown found" branch, which lists all available project slugs.

**Sessions still show up as "Pickup putdown handoff" in `/resume`:**
1. Check the script is there: `ls ~/.claude/skills/putdown/scripts/name_session.py`. If not, re-run the install line.
2. Check `python3 --version` works.
3. If the skill printed `session name: not set`, type the `/rename` line it gave you. `session name: kept your name` means you had already named that session, and the skills never replace a name you typed.

**`/newproject` keeps asking about `WORKSPACE_DIR`:**
Export it in your shell rc so it persists across sessions (see step 2 above).

## Using OpenAI Codex instead (or as well)

All eight skills also ship a **Codex version** in [`codex/`](codex/). Codex uses the same open
[Agent Skills](https://agentskills.io/specification) format, so these are the same skills with the
Claude-only parts swapped for Codex equivalents. They're generated, not hand-copied, so the two
versions can't drift. See [MAINTAINING.md](MAINTAINING.md#codex-versions).

Per unit, each line self-contained:

```bash
# The Session Continuity Loop (always together):
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/{pickup,openthreads,lookback,takenotes,putdown} ~/.agents/skills/ && rm -rf "$d"
# Stand-alone, pick any:
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/newproject ~/.agents/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/skill-dict ~/.agents/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/grill-me ~/.agents/skills/ && rm -rf "$d"
```

Or all eight from one clone:

```bash
git clone https://github.com/cabaynes/charles-agent-skills.git
mkdir -p ~/.agents/skills
cp -r charles-agent-skills/codex/{pickup,openthreads,lookback,takenotes,putdown,newproject,grill-me,skill-dict} ~/.agents/skills/
```

The same install rule applies: `putdown`, `pickup`, `takenotes`, `openthreads` and `lookback` go together. Start a new Codex
chat afterwards so the skills register.

| | Claude Code | Codex |
|---|---|---|
| Run a skill | `/putdown` | `$putdown` (or pick it from `/skills`) |
| Project instructions | `CLAUDE.md` | `AGENTS.md` |
| Handoff files | `~/.claude/putdowns/<project>/` | `~/.codex/putdowns/<project>/` |
| Open threads (`openthreads`) | `OPEN-THREADS.md` at the repo root (private repo), else `~/.claude/putdowns/<project>/` | same file; the out-of-repo copy lives in `~/.codex/putdowns/<project>/` |
| Saved knowledge (`takenotes`) | Claude Code's memory folders | Markdown notes in `~/.codex/notes/global/` and `~/.codex/notes/projects/<slug>/` |
| Fresh context | `/clear` (CLI) or a new window | `/new` (CLI) or **New chat** (app) |

- **How notes load in Codex.** Codex doesn't load a notes folder by itself. The first time
  `$takenotes` saves something, it appends a short block to your global `~/.codex/AGENTS.md` telling
  every session to read the notes indexes. It never rewrites what's already there. Codex's own
  built-in memories are left alone; `takenotes` never writes to them.
- **Using both tools on one repo.** Handoffs committed to a private repo's `.putdowns/` folder use
  the same format, so a putdown written in one tool can be picked up in the other.
- **Tested in Codex.** Each skill has an end-to-end scenario run through `codex exec` in a throwaway
  environment (49/49), plus a spec check and a behavior rubric. Full results:
  [`tests/codex/RESULTS.md`](tests/codex/RESULTS.md). The trigger-accuracy numbers in
  [eval-results.md](eval-results.md) were measured on Claude Code only.

## Uninstall

```bash
rm -rf ~/.claude/skills/{pickup,openthreads,lookback,takenotes,putdown,newproject,grill-me,skill-dict}
rm -f ~/CLAUDE/scripts/fanout-memory.sh   # only if you installed the workspace pattern; leaves your memory symlinks in place
```

Restart Claude Code in a fresh window.
