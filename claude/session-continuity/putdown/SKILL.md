---
name: putdown
description: Writes a session handoff file that a fresh Claude Code session reads via /pickup, harvests durable knowledge into memory and CLAUDE.md (via /takenotes when installed), then commits and pushes all session work. Use when the user says "putdown", when ending or stepping away from a working session, or when the context window is filling up (around 50% used). Do NOT use for pausing media, downloads, background processes, or VMs.
argument-hint: "[project-slug]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Grep
  - Glob
---

# /putdown — Context handoff before clearing

The user is about to clear the context window and start fresh. Your job: capture **everything a new agent would need** so the next session loses no momentum.

> A stray `.checkpoints/` folder is the old name for `.putdowns/`: treat its files as putdowns.

## Step 0 — Announce what's about to run

`/takenotes` and `/openthreads` ship with this skill as part of the Session Continuity Loop (openthreads + takenotes + putdown + pickup), so a putdown is three operations, not one. Print this first so the user knows what's running and in what order:

```
/putdown runs three skills, in this order:
  1. /takenotes   — harvest this session into memory, CLAUDE.md, and docs/
  2. /putdown     — write the handoff file
  3. /openthreads — reconcile the project's OPEN-THREADS.md against it, then commit and push everything
```

If `/takenotes` is missing (someone installed only part of the set), print this instead of the announcement:

```
/putdown: takenotes isn't installed — the Session Continuity Loop is openthreads + takenotes + putdown + pickup.
          Using the reduced memory step instead; install takenotes for the full harvest.
```

If `/openthreads` is missing, drop line 3 from the announcement, skip Step 4.4, and say so on its line in Step 5.

Either way this is an announcement, not a prompt — don't wait for confirmation, continue to Step 1.

## Step 1 — Read current state (parallel)

Before writing anything, gather context. Run these in parallel:

- `pwd` — where the session is rooted
- `git status` and `git log --oneline -10` — if it's a git repo (skip silently if not)
- `git diff --stat` — what's changed, uncommitted
- Read the project-level `CLAUDE.md` if one exists in the CWD
- Read `~/.claude/projects/<project-slug>/memory/MEMORY.md` to know which memory files exist
- Check the current TodoWrite list state (if you have one in this session — recall from conversation, don't invent)
- `echo "$CLAUDE_CODE_ENTRYPOINT"` — which surface this is. `cli` = terminal (standalone **or** VSCode's integrated terminal); a value containing `vscode` = VSCode's visual-editor chat panel; a value containing `desktop` = the Claude desktop app's Code tab; empty or anything else = unknown. This decides the clear-context and finish instructions in Step 5.

Also pull from your conversation memory:
- What was the user actually trying to accomplish in this session?
- What did you finish? What's half-done?
- What file paths and line numbers are you in the middle of?
- What did you try that didn't work, and why?
- Any decisions made with non-obvious rationale?
- Any errors, blockers, or open questions waiting on the user?

## Steps 2–3 — Harvest durable knowledge

**Invoke `/takenotes`** — it ships with this skill as part of the Session Continuity Loop —
**and follow it to completion before continuing.** It harvests the session, reconciles what
is already in memory and `CLAUDE.md` against what this session actually established (correcting
anything that has since become false), and routes each finding to memory, `CLAUDE.md`, or a `docs/`
spoke.

**If it's missing** (a partial install — Step 0 already told the user), do this inline instead — a reduced version with no reconcile pass:

- Update auto-memory **only** for things matching the memory rules (user, feedback, project,
  reference). If a `project_*.md` memory exists, update it with current state (status, what's next,
  blockers), converting relative dates to absolute.
- If the user corrected your approach this session, save that as feedback. If you learned something
  about their role or preferences, update the user memory.
- If there's a `CLAUDE.md` in the project directory, add or update **stable** facts only
  (architecture, conventions, how to run and test it). Do NOT put session state in it — that belongs
  in the handoff file. If none exists and the project has accumulated real conventions, suggest
  creating one; don't create it unprompted.

Either way, two things hold:

- **Ephemeral session state stays out of memory.** It belongs in the handoff file below.
- **Nothing here commits.** Step 4.5 commits and pushes everything, including whatever this step wrote.

Keep the result — you'll echo a one-line version in Step 5.

**Then measure the memory index** — this step may have just grown it. Claude Code loads only the
first 200 lines and 25,000 characters of a project's `MEMORY.md` and silently drops the rest from the
bottom:

```bash
f="$HOME/.claude/projects/$(pwd | sed 's|[/.]|-|g')/memory/MEMORY.md"; [ -f "$f" ] && echo "$(wc -m <"$f") chars, $(wc -l <"$f") lines"
```

Over **22,000 characters or 180 lines** → add a ⚠️ line to the Step 5 summary with the numbers and
the fix: shorten long index lines and move detail into the memory files themselves (in the workspace
pattern, `fanout-memory.sh --check` reports every project's index). Under it, say nothing.

**Then measure CLAUDE.md** — it loads in full every session (and so does every CLAUDE.md in the
folders above the project):

```bash
wc -m -l CLAUDE.md 2>/dev/null; awk 'length>1000{print "line "NR": "length" chars"}' CLAUDE.md 2>/dev/null
```

Over **12,000 characters**, or any line over 1,000 characters → add a ⚠️ line to the Step 5 summary
with the numbers and suggest a dedicated trim pass (`/doctor prompt-audit` for a second opinion, then a
reviewed rewrite that moves history and procedures to `docs/`). Don't attempt a whole-file rewrite at
the end of a putdown. Under it, say nothing.

**Every 10th putdown, suggest an instruction audit.** `/takenotes` only reconciles what a session
touched, so facts that change outside any session (a server's cron, a cloud console setting) and
contradictions between CLAUDE.md and its `docs/` go stale unnoticed. Count this project's putdowns,
including the one Step 4 is about to write:

```bash
echo $(( $(ls ~/.claude/putdowns/<project-slug>/*.md 2>/dev/null | wc -l) + 1 ))
```

When the number is a multiple of 10, add to the Step 5 summary: `🩺 Putdown #<n> for this project —
worth running /doctor prompt-audit at the start of the next session (stale facts, contradictions
between CLAUDE.md and docs/, references to files that no longer exist).` `/doctor` is a built-in
command the user types; Claude can't invoke it. Otherwise say nothing.

## Step 4 — Write the handoff file

Save to `~/.claude/putdowns/<project-slug>/<YYYY-MM-DD-HHMM>.md`. Create the per-project subfolder if it doesn't exist (`mkdir -p`).

**Determining `<project-slug>`:**
- If the user passed an argument (e.g. `/putdown my-app`), use that as the slug. This is the right choice when the CWD is a parent folder containing multiple projects (e.g. CWD is `CLAUDE` but the work is about my-app).
- Otherwise, use the basename of the CWD (e.g. `my-app`, `RecipeBox`).
- If the CWD basename looks like a multi-project parent (e.g. `CLAUDE`) and no argument was given, **ask the user** which project this putdown is for before saving — don't dump it under the parent folder name.

Use this structure exactly — the next agent will be reading it cold:

```markdown
# Putdown: <project> — <date> <time>

**CWD**: <absolute path>
**Branch / git state**: <branch, ahead/behind, dirty file count>
**Session title**: <3–7 plain words naming the work, e.g. "Checkout page tax rounding bug" — no quotes, backticks or `$`; never "putdown", "pickup" or "session">
**Session goal (this conversation)**: <one paragraph — what the user came to do>

## Where we are right now
<2-4 sentences. The single most important section. If the next agent reads only this, they should be unblocked.>

## Must address next session
- <specific item the next session must not let slip — or "none">

## What's done this session
- <bullet>
- <bullet>

## What's in progress (resume here)
- <task>: <file:line>, <what state it's in>, <what's left>

## Immediate next steps (in order)
1. <concrete action with file path>
2. <concrete action>
3. <concrete action>

## Blockers / open questions for the user
- <thing waiting on user decision, or "none">

## Key decisions made & why
- <decision>: <rationale — especially anything non-obvious from the code>

## What NOT to redo
- <approaches already tried and rejected, with why — saves the next agent from repeating>

## Environment state
- Dev servers running: <list or "none">
- Background processes: <list or "none">
- Modified-but-uncommitted files: <list — should be "none" after Step 4.5 commits>
- Pushed to origin: <branch @ short SHA — filled in by Step 4.5; or "no remote" / "PUSH FAILED: <why>">
- Anything the user needs to manually do before resuming: <list or "none">
- Restart needed: <"yes — <what changed>" or "no"> (see the restart test below)

## First message to paste in the new session
> /pickup
```

**"Must address next session" replaces a hand-written pickup prompt.** Put here anything the user asked
to carry forward ("make sure next time we…"), plus anything whose slipping would waste or break work
(an unverified fix, a promised check, a deadline). Keep it to the few items that truly must happen —
routine next steps belong in "Immediate next steps". `/pickup` echoes this section verbatim in its
briefing, so the user can see it landed. If the user asks for "a prompt to paste into the next
session", or to "leave a note for the next agent" / "tell them exactly where we left off", write its
content into this section and tell them plain `/pickup` will surface it — don't produce a separate
chat-only prompt (it isn't saved or committed, and it's lost if not copied).

**"What's in progress (resume here)" is the mid-task pointer.** Users often put down in the middle of
a task just to free context and keep going. When work is unfinished, each line names the exact spot:
file and line (or commit, doc, or command), the state it's in, and the very next action. `/pickup`
shows this section in its briefing and resumes it first.

**Restart test — fill the "Restart needed" line from this, not from memory.** Did this session
install, enable, disable, or update a plugin, MCP server, hook, or skill, or edit a `settings.json`
(`~/.claude/` or the project's `.claude/`)? If yes, the running `claude` process keeps the old ones
loaded through `/clear` — it reads them only at launch. Write `yes — <what changed>`, put "quit and
relaunch `claude`" (never "`/clear`") on the manual-steps line, and use the restart wording in Step 5.

## Step 4.2 — Name this session

Run this once the handoff file is saved, with the same words as its `**Session title**:` line:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/name_session.py" "<session title>"
```

It names the conversation in the `/resume` list after the work instead of after its first message, and
keeps any name the user typed. Keep the line it prints for Step 5. If the script is missing, skip this step.

## Step 4.4 — Reconcile the project's open threads (invoke `/openthreads reconcile`)

**Invoke the `openthreads` skill in `reconcile` mode and follow it to completion before continuing.**
(If it's missing — Step 0 already told the user — skip this step.)

The handoff file above is this *session's* ledger; `OPEN-THREADS.md` is the *project's*. Reconcile
moves what this session finished into the file's Closed section (rewritten as the outcome — what
shipped and where it's logged), moves into the open list anything from "Immediate next steps",
"Blockers", and "Must address" that **won't be picked up next session** — so a parked item survives
longer than the putdown that first mentioned it — and prunes Closed lines older than 60 days.
Items the next session *will* pick up stay
in the putdown only; the two files never carry the same line. If the project has no `OPEN-THREADS.md`
and nothing is left over, skip without creating one and say so in Step 5.

Keep its one-line delta — you'll echo it in Step 5.

## Step 4.5 — Commit + push (a putdown means the session is ending)

Skip this step entirely if the CWD is not a git repo.

1. **In-repo putdown copy — private repos only.** If the repo is **private** AND its contents are not publicly served (a GitHub Pages site publishes everything on its deployed branch), copy the just-written handoff file to `<repo>/.putdowns/<same-YYYY-MM-DD-HHMM>.md` (`mkdir -p .putdowns`). This is what makes the putdown readable from Claude Code on the web. For **public repos** and Pages-served repos, skip the copy — committed putdowns there would be published; the local file in `~/.claude/putdowns/` is the only copy. Check visibility with `gh repo view --json visibility` or the project CLAUDE.md; if still unsure, skip the copy and say so.
2. **Secrets gate before staging.** Run `git status --porcelain` and review the file list. Never stage `.env*` (except `.env.example`), `secrets*`, `*.pem`, `*.key`, or credential files — they should already be gitignored; if one shows up untracked, add it to `.gitignore` instead of committing it. Never use `git add -f`.
3. **Commit everything** with a descriptive message summarizing the session's work (not just "putdown" — say what changed). Include the in-repo putdown copy from substep 1.
4. **Push** the current branch if a remote exists (`git push`, or `git push -u origin <branch>` for a new branch). Then fill in the "Pushed to origin" line **in the local handoff file only** (`~/.claude/putdowns/…`, outside the repo) with `<branch> @ <short SHA>`. **Never edit or re-commit the in-repo copy after the push:** a file can't hold the SHA of the commit that contains it, so a refresh leaves the repo dirty or needs a second commit whose SHA is again one behind. Before committing, write the in-repo copy's line as `<branch> — pushed in the commit that added this file (git log -1 -- .putdowns/<file>)`. If there is **no remote** or the **push fails**, write that prominently in the handoff file and tell the user in Step 5 — never fail silently; unpushed work is invisible to web sessions.

## Step 5 — Show it to the user

After saving, print to chat — in this exact order:
1. The full path to the saved putdown file (so they can re-open it later)
2. **How to go on from here, matched to the current surface.** Use the `CLAUDE_CODE_ENTRYPOINT` value you read in Step 1 — the right way to free context differs by surface, so don't give the wrong one. Give two short lines: **keep going fresh** (clear the context, then `/pickup`) and **finished for now** (end the session). Both matter: a putdown saves the work but does not end the session, and a terminal session whose window is closed without ending it keeps running in the background — a later resume of the same conversation then runs a second copy of it.
   - **Terminal CLI** (`CLAUDE_CODE_ENTRYPOINT` is `cli`) — this covers both a standalone terminal and VSCode's *integrated terminal*.
     - Keep going fresh: `/clear` genuinely frees the context window here — type `/clear`, then `/pickup`. No window juggling needed.
     - Finished for now: type `/exit` (or press `Ctrl+C` twice), then close the terminal tab. Closing the window alone leaves Claude running in the background.
     - **Exception — the handoff says "Restart needed: yes"** (replaces *Keep going fresh*): `/clear` won't unload the old plugins, MCP servers, hooks, skills, or settings — the process must be restarted. Tell them to fully quit (`/exit`, or `Ctrl+C` twice) and relaunch `claude`, then `/pickup`. Don't mention `/clear` at all in this case.
   - **VSCode chat panel** (`CLAUDE_CODE_ENTRYPOINT` contains `vscode`) — `/clear` does **not** reliably free context here.
     - Keep going fresh: **`Cmd+W` to close this Claude Code tab, then open a new one** (Command Palette → *Claude Code: Open in New Tab*), then `/pickup`. (Closing affects only this tab — other VSCode windows stay untouched. `Cmd+Shift+P → "Developer: Reload Window"` does NOT free the context window — you confirmed this.)
     - Finished for now: `Cmd+W` to close the Claude Code tab.
   - **Claude desktop app, Code tab** (`CLAUDE_CODE_ENTRYPOINT` contains `desktop`) — there is no `/exit` here.
     - Keep going fresh: click **+ New** in the sidebar (or `Cmd+N`), pick the same project folder, then `/pickup`.
     - Finished for now: close the session with `Cmd+W`, or archive it from its menu in the sidebar.
   - **Unknown surface** (empty, or any other value) — give the VSCode chat panel and desktop app lines both, each labelled.
3. A code block containing exactly `/pickup` — what they type once the context is cleared (in the CLI, right after `/clear`; in a new/reopened window otherwise)
4. **The result of Steps 2–3, labelled with its source** — what memory, `CLAUDE.md`, and `docs/` files were written or corrected. If `/takenotes` ran, label it as such so the user can see each skill fired, e.g. `takenotes: 2 memories updated, 1 created, CLAUDE.md +3 lines`. If nothing durable was found, say so explicitly rather than omitting the line — a silent absence looks like a skipped step.
5. **The `/openthreads reconcile` delta, labelled** — `openthreads: 2 done, 3 added, 1 started, 0 pruned`,
   or `openthreads: nothing to reconcile` / `openthreads: no OPEN-THREADS.md in this project` /
   `openthreads: not installed`. Same rule as takenotes: a silent absence looks like a skipped step.
6. The commit + push result: `<branch> @ <short SHA> pushed to <repo>` — or a **prominent warning** if there was no remote or the push failed (that work is invisible to Claude Code on the web until pushed)
7. The `session name: …` line from Step 4.2. If it says the name was not set, show the `/rename` line it gives in a code block, to type before clearing.

Keep your final reply tight — the handoff document does the heavy lifting; don't summarize it again in chat.

## Notes on judgment

- **Be specific, not generic.** "Continue working on the auth flow" is useless. "In `<workspace-root>/my-app/src/export.py:142`, the `--seed` flag isn't being passed to the renderer; need to add it to the request payload" is useful.
- **Include failure context.** If you spent 20 minutes ruling something out, write it down so the next agent doesn't repeat it.
- **Don't overwrite prior putdowns.** Each is timestamped; keep history.
- **If the project is brand new and there's nothing meaningful to hand off, say so** rather than padding with filler.
