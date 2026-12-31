# Changelog

All notable changes to this project will be documented here. Format roughly follows [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Changed
- /newproject: when the answer to the one-line description question runs to several sentences, the skill now writes the one-liner itself, keeps the full answer under Project goals in the starter file, and says which wording it chose (before, it had no guidance and could ask again or squeeze the whole idea into one line).

## [0.14.0] — 2026-12-28

Codex: openthreads, putdown and pickup re-run end to end, 25/25; spec check 72/72. The other five Codex skills are
unchanged since 0.13.0 and were not re-run.

### Added

- **pickup + putdown name the session after the work** (Claude Code). Claude Code titles a session from its first
  message, so every session opened with `/pickup` looked the same in the `/resume` list. Handoffs now carry a
  `**Session title**:` line, and both skills set it as the session's name through the built-in `/rename`
  (`putdown/scripts/name_session.py`, needs `python3`; no hook or settings change). A name you typed yourself is
  kept; one that `/clear` carried over from the last session is replaced. If naming fails, the skill shows a
  `/rename` line to type. Tested on Claude Code 2.1.358. Codex handoffs carry the title line too, but the Codex
  versions don't rename the chat.

## [0.13.0] — 2026-12-18

Full Codex suite **49/49** on Codex CLI `0.160.0` (tests/codex/RESULTS.md); spec check 72/72.

### Changed

- **README rewritten for first-time visitors:** what the skills are and how they're tested come first, then an animated
  diagram of the loop (`assets/session-continuity-loop.svg`), then each skill in the order you use it. Nothing scrolls
  sideways on a phone. The repo layout moved to MAINTAINING.md.
- **CONTRIBUTING.md rewritten:** lookback added, the loop treated as one set of five, contributor steps that edit
  `claude/` and rebuild `codex/`, and a personal-path check that matches what the repo actually contains.
- **The loop is listed in order of use everywhere** (pickup, openthreads, lookback, takenotes, putdown): README,
  INSTALL.md, the loop guide, workspace/README.md, MAINTAINING.md and the install test. Install commands copy the
  same folders as before.
- **Each skill's README now leads with the one-line installer** (the same line as INSTALL.md, which works on a fresh
  machine), with the copy-from-a-clone commands second. Covers the loop guide, `/newproject`, `/skill-dict` and
  `/grill-me`.
- **putdown:** the rename history at the top (`/checkpoint` to `/putdown`, June 2026) is now one line telling the
  agent to treat a stray `.checkpoints/` folder as putdowns. The rest was history the agent didn't need on every run.
- **takenotes:** dropped the repeated "do not skip it" lines and changed "answer this question out loud, every run" to
  "check this question before moving on". Current models follow a rule stated once, and they already think before
  they answer, so writing the answer out only added output. Found with `/doctor prompt-audit`.
- **openthreads has a new layout.** `OPEN-THREADS.md` is now laid out like a small planning board: `##` for an area
  (most folders have one, named after the project), `###` for a project inside it, and one line per task. Each task
  has a short ID (`T-7`) you can refer to in conversation, a plain-words headline, its status (`Not Started` or
  `In Progress`), whose turn it is (`waiting on you`, `waiting on the agent`, or an outside party) and any due date,
  with the details underneath. This replaces the four fixed sections (Due now, Decisions, Work, Outside), so one
  project's work stays together. A file in the old layout is converted the first time any mode touches it, with
  every task kept and old Closed lines left as they were. An existing file now always stays where it is, even when the skill can't tell whether the repo is public; it says so and leaves the move to you. The description didn't change, so the trigger eval still
  applies.
- **pickup and putdown match the new layout.** pickup's briefing counts tasks per area, how many are in progress,
  how many are waiting on you, and what's due within 7 days or overdue. putdown's summary line now reads
  `openthreads: 2 done, 3 added, 1 started, 0 pruned`.
- **skill-dict checks personal copies of other people's skills.** An entry with an `upstream-check:` field (a skill
  copied from its author's repo and changed locally) is checked with that command, and the update is a merge by
  hand, never a re-download that would wipe the local changes.
- **For maintainers: pickup is now a hand-maintained public version**, like putdown, takenotes and openthreads,
  because the maintainer's local copy calls scripts only that workspace has. `scripts/snapshot.sh --check` lists
  every local change that isn't published yet, and `--mark <skill>` records a port. The residue check also catches
  workspace script paths and private names now. See MAINTAINING.md.
- **grill-me asks in rounds**, taken from Matt Pocock's `grilling` skill. Each round asks every question that can be
  answered now, numbered, with a recommended answer, and worded so that "yes" accepts it. It also saves the session
  file after every reply instead of when a topic closes, names the file from the topic instead of asking for a name,
  looks facts up instead of asking for them, and waits for you to confirm what you agreed before anything gets built.
  The grill-me README's Origins section now credits Matt Pocock and lists what was adapted. The description didn't
  change, so the trigger eval still applies; the new behaviour was checked on nine scenarios (eval-results.md).
- **Trigger evals re-run for putdown and takenotes** on the descriptions this release ships (both had changed since
  their last test): 10/10 recall and 10/10 precision from each of three judges choosing among all five loop skills.
  Details in eval-results.md.

## [0.12.0] — 2026-12-01

### Added

- **lookback**, the fifth Session Continuity Loop skill, for Claude Code and Codex. Say "remember when I asked you to
  speed up the door alerts?" and it finds the earlier session, in this project or any other, even months back. It reads
  the handoffs, notes and memory the loop already wrote first, and only then searches past Claude Code and Codex
  conversations, answering with quoted lines and their source (a file path, or the date, project and session id). It
  isn't a step in the putdown-to-pickup cycle; it works from the past whenever asked.
- **lookback/scripts/sessions.py**, the search it runs: lists and searches both tools' saved conversations with literal
  case-insensitive matching, local-time dates, a rebuildable cache, and no writes outside the cache. It skips scripted
  runs and the running session by default and fails soft on a bad line or an unreadable history.
- **Trigger eval:** `/lookback` scores 10/10 precision and 10/10 recall with all three judges, each choosing among
  all five loop skills; `/pickup` re-run with lookback in the list is unchanged at 10/10 and 10/10.

### Changed

- **build-codex.py** carries a skill's `scripts/` folder into the Codex build.
- **tests/codex/run_tests.py** gains a lookback scenario, an ephemeral flag, and anchored 429 (usage limit) detection,
  so a rate-limit message in a skill's own output isn't mistaken for the run being blocked, and a 429 backoff that
  waits and retries a rate-limited scenario instead of giving up.
- **tests/codex/lookback_autofire.py** measures whether lookback fires on its own from plain phrasing.
- Docs and install lines now list five loop skills instead of four: `README.md`, `INSTALL.md`,
  `claude/session-continuity/README.md`, `workspace/README.md`, `tests/install-oneliners.sh`.

### Fixed (final review)

- **lookback's search commands can't abort in zsh.** Step 2 used bare `*` globs (`~/.claude/projects/*/memory/`);
  in zsh a glob that matches nothing aborts the whole command, so a Codex-only user's all-projects search silently
  searched nothing. It now uses `find` with quoted patterns, adds Codex putdowns to the all-projects search, says to
  turn a project name into the memory-folder form first, and how to quote a term containing `'`.
- **Codex app worktrees** (`$CODEX_HOME/worktrees/<id>/<Project>`) count as their main checkout, found with one
  cached `git rev-parse --git-common-dir` per worktree, or by project name once the worktree is gone. **Why:** the
  old rule treated them like Claude Code's in-repo worktrees and turned `~/.codex/worktrees/a1b2/myrepo` into the
  home folder.
- **sessions.py:** the cache folder name carries a format version (`claude-v1-<hash>`), so a reader fix reaches
  sessions cached before it; an unreadable history root warns instead of crashing on Python 3.9-3.11; a Codex home
  with `#`, `?` or `%` in its path opens its databases; a lone surrogate in old text no longer stops printing;
  `show --around` outside the session says so and exits 1; Claude user messages are filtered per text block, and
  VS Code's `<ide_…>` context blocks are skipped.
- **lookback SKILL.md:** never grep the raw conversation folders; a hit inside an earlier lookback answer is
  secondhand; pass a subfolder-started project as the path `sessions.py projects` prints.
- Stale counts: spec check 72/72 (README, RESULTS), eight skills, RESULTS heading now 2026-12-01 (0.12.0).

### Tested

- **Codex end-to-end suite: 46/46** on Codex CLI 0.160.0 (ChatGPT plan), including lookback's four checks.
- **Codex auto-fire: 5/5.** All five prompts that never name lookback showed lookback's SKILL.md being opened in
  the run log.

## [0.11.15] — 2026-11-30

### Fixed

- **workspace/fanout-memory.sh** removes a project's symlink to a universal that was deleted from the hub
  (`− removed dead link …`). Only links pointing into the hub are touched; a project's own symlinks are left alone.
- **workspace/fanout-memory.sh** reads a `hook:` or `pinned:` nested under `metadata:` when the note has no
  top-level one; a top-level key still wins. **Why:** Claude Code's memory writer nests extra keys there, so two
  of the maintainer's notes had hooks the script never saw and fell back to a cut-down description.
- **workspace/fanout-memory.sh** refuses an unknown `-flag` (exit 2) instead of taking it as a project name and
  creating a fake project folder. `workspace/test-fanout.sh`: 63 checks.

## [0.11.14] — 2026-11-30

### Fixed

- **workspace/fanout-memory.sh** drops a MEMORY.md line whose relative link points at a file that no longer
  exists in that memory folder, and prints `− dropped dead link: …` for each. **Why:** when a universal note was
  deleted from the hub, its line was no longer recognized as generated, so the rebuild kept it as one of the
  project's own lines and moved the dead link into `## This project` in every index (seen on the maintainer's
  machine: three deleted notes, ~22 indexes, stripped by hand). A dangling symlink counts as missing; absolute
  paths (like the SHARED-NOTES.md pointer) and URLs are left alone. `workspace/test-fanout.sh` adds a test for it
  (55 checks).

## [0.11.13] — 2026-11-30

### Changed

- **pickup** checks for plugin changes made since the running `claude` process started, whether or not the putdown
  mentions a restart: `~/.claude/plugins/installed_plugins.json` newer than the process means a plugin was installed,
  updated or removed and isn't loaded yet; a newer `settings.json` is compared against the plugin skills actually
  loaded, to catch a pending enable/disable. Either one adds a ⚠️ relaunch line. **Why:** a plugin change made from
  one folder's session never reached another folder's putdown, so a long-running session in that folder did
  `/clear` + `/pickup` and kept using a plugin that had been disabled. Other `settings.json` edits are ignored on
  purpose: hooks and env vars reload live (tested on Claude Code 2.1.332), and so do skills.
- **Codex:** unchanged (no plugin layer); the overlay drops the new check, and the build is byte-identical. Codex
  test suite re-run 2026-11-30 once the rate limit cleared: **42/42** (Codex CLI 0.160.0; covers 0.11.12 too).

## [0.11.12] — 2026-11-25

### Changed

- **putdown** measures CLAUDE.md at the end of the harvest step: over 12,000 characters, or a line over 1,000,
  adds a ⚠️ line suggesting a dedicated trim pass (never a rewrite during the putdown).
- **putdown** suggests `/doctor prompt-audit` on every 10th putdown of a project, counted from the handoff files
  already in `~/.claude/putdowns/<project-slug>/` (no new state). **Why:** `/takenotes` only reconciles what a
  session touched; facts that change outside any session (a server's cron, a cloud console setting) and
  contradictions between CLAUDE.md and its docs were found stale in four of the maintainer's projects at once.
  The user types `/doctor` — Claude can't invoke built-in commands.
- **Codex:** putdown measures AGENTS.md the same way; there is no `/doctor` equivalent, so no audit line. Codex build clean; the Codex test re-run, delayed by the Codex usage limit, passed **42/42** on 2026-11-30 (see 0.11.13).

## [0.11.11] — 2026-11-25

### Changed

- **Why:** takenotes guarded CLAUDE.md with a 250-line cap, and the maintainer's files all passed it while growing
  sideways: bullets were rewritten in place with "since …" / "was X until …" trails, so one file reached 58,196
  characters in 222 lines (one line was 5,313 characters). Context cost is characters. Anthropic's current guidance
  (code.claude.com/docs/en/memory and /best-practices) is under 200 lines, and only what Claude can't find in the code.
- **takenotes:** CLAUDE.md is measured in characters — budget 12,000 characters and 200 lines, no line over 500
  characters (Step 1d measures with `wc -m` and `awk`). New gate 0: a file already over budget is trimmed before
  anything is added (history, code tours, procedures out first) and must end smaller than it started. Gate 1 adds the
  test "could Claude find this by reading the code, and would it look?" and "replace a changed fact, don't annotate it".
- **pickup:** flags a CLAUDE.md over budget as a ⚠️ line in the brief; it never trims.
- **Codex:** the same rules for `AGENTS.md` (overlays for takenotes and pickup). Codex tests 42/42.
- **workspace:** `CLAUDE.md.template` gives the character budget; `STACK.md` describes the size check.

## [0.11.10] — 2026-11-19

### Changed

- **Why:** 0.11.8 put each project's own notes above the shared list, but the shared list still grew by one line with
  every new shared memory. The maintainer's indexes reached 175 of Claude Code's 200 lines, and past the limit the
  bottom of the list is dropped with no say in which notes go.
- **workspace/fanout-memory.sh:** each `MEMORY.md` index is capped at 150 lines (`FANOUT_INDEX_LINES` changes it). The
  pinned block and the project's own lines are always written in full; the shared list fills the room left with the most
  recently updated memories, and one line, "- …and N older shared notes not listed here …", points to `SHARED-NOTES.md`
  for the rest. That line is regenerated on every run, never kept as a project line. Still plain bash 3.2 (macOS);
  modification times from `stat -f %m`, falling back to GNU `stat -c %Y`.
- **workspace/test-fanout.sh:** 13 → 14 scenarios (47 checks): a hub with 160 shared memories keeps the index within
  the budget, keeps the newest, leaves the oldest to the full list, keeps the project line, changes nothing on a second
  run, and honours `FANOUT_INDEX_LINES`.
- **workspace/README.md:** the `fanout-memory.sh` row describes the cap.

## [0.11.9] — 2026-11-19

### Changed

- **Why:** a putdown saves the work but doesn't end the session. A terminal session whose window is closed without
  ending it keeps running in the background, and resuming that conversation later starts a second copy, so stale and
  doubled sessions pile up. The maintainer found 15 running at once. Separately, `/putdown` treated every non-terminal
  surface as VS Code's chat panel, so people on the Claude desktop app were told to open a new VS Code window.
- **putdown:** the closing instructions now give two lines for the current surface: **keep going fresh** and
  **finished for now**. Terminal: `/clear` then `/pickup`, or `/exit` (or `Ctrl+C` twice) and close the tab. VS Code
  chat panel: close the tab with `Cmd+W` and open a new one, or just close it. Claude desktop app (new): **+ New** (`Cmd+N`)
  in the same folder then `/pickup`, or close the session with `Cmd+W` / archive it; there's no `/exit` there. An unknown
  surface gets the VS Code and desktop lines both. Step 1 now reads `CLAUDE_CODE_ENTRYPOINT` values containing `vscode`
  or `desktop`. The "Restart needed" exception is unchanged.
- **Codex:** output unchanged (its closing section is its own); the overlay's quoted Step 1 line follows the new wording.

## [0.11.8] — 2026-11-11

### Changed

- **Why:** Claude Code loads only the first **200 lines and 25,000 characters** of a project's
  `MEMORY.md` and silently drops the rest from the bottom, with only a warning the model sees. In a
  shared-memory workspace every project's index carries one line per shared memory, so the shared
  list alone can fill the budget, and the project's own notes, added last, stop loading. The
  maintainer's own workspace hit this: 124 shared lines took ~28.7 KB in every project.
- **workspace/fanout-memory.sh:** rebuilds every `MEMORY.md` index on each run instead of only
  appending missing lines, so stale lines are refreshed too. Layout: shared memories marked
  `pinned: true` first, with a pointer to a new hub file `SHARED-NOTES.md` (every shared memory with
  its full description, the fallback if an index is ever cut), then the project's own lines kept
  word for word, then the other shared memories. A shared memory's line is its new `hook:`
  frontmatter line (90 characters max), or its description cut to 90 characters. `--all` also
  rebuilds the hub's own index. A project's own copy of a shared file stays a project line. Every
  run ends with a size report; the new `--check [name]` reports without writing and exits 1 over
  22,000 characters or 180 lines. Still plain bash, still runs on macOS's bash 3.2.
- **workspace/test-fanout.sh:** 8 → 13 scenarios (37 checks): hooks replace stale lines, project
  lines stay put above the shared list, pinned first, local copies untouched, hub index rebuilt, a
  second run changes nothing, `--check` flags an oversized index.
- **pickup:** Step 2 measures this project's `MEMORY.md` and briefs a ⚠️ line at 22,000 characters
  or 180 lines, or when the context shows Claude Code's "Only part of it was loaded" warning.
- **putdown:** after the harvest, the same measurement; over the threshold, a ⚠️ line in the summary.
- **takenotes:** index lines stay under ~150 characters and go near the top (under `## This
  project` when the index has it); when the sync generates the shared list, a shared memory gets a
  `hook:` line instead of a hand-written index line.
- **Workspace guide and umbrella template:** the profile prompt and the universal-rule prompt write
  a `hook:` line and let the helper build the index.
- **Codex:** unchanged. Codex has no `MEMORY.md`, so the overlays remove the new passages; the built
  Codex skills are byte-identical to 0.11.7 (spec check 63/63), so the Codex suite was not re-run.

## [0.11.7] — 2026-11-01

### Changed

- **grill-me:** shortened from 2,327 to 1,449 words with every rule kept: repeated examples, three
  near-identical per-domain paragraphs, and a list of nine command-line tools (most not installed on
  a typical machine) are gone; it now says to use whatever search tools are available and check a
  tool exists before relying on it. The description is unchanged. Behaviour re-tested on six
  scenarios — doesn't start the task, waits for a plan name, states contradictions directly, defers
  with a risk note, reads decisions back, stays in the user's domain, resumes from the file — old
  text 3/3 runs, new text 4/4. Details in [eval-results.md](eval-results.md).
- **Codex:** grill-me rebuilt; its overlay no longer patches the removed tool list. Codex `grill-me`
  scenario 4/4.

## [0.11.6] — 2026-11-01

### Changed

- **skill-dict:** the description now says when *not* to use it — "Do NOT use for writing, editing
  or testing a skill itself, or for installing or updating plugins" — and names the `check-updates`
  case ("asks which installed plugins have newer versions upstream"), which it never mentioned. This
  was the one miss in the Codex spec check; it now passes **63/63**. The trigger eval was re-run with
  three judges on the old and new descriptions: 20/20 in all six runs, and the update-check query that
  was borderline before is now an exact match. Details in [eval-results.md](eval-results.md).
- **skill-dict:** the "Preserve hand-edits" rule ended in a lowercase "your edits win." after
  sanitizing; it now reads "The user's edits win."
- **Codex:** the same description change, worded for Codex ("plugins or skills").

## [0.11.5] — 2026-11-01

### Changed

- **putdown:** the handoff gets a `Restart needed:` line, filled from a restart test. If the session
  installed, enabled, disabled, or updated a plugin, MCP server, hook, or skill, or edited a
  `settings.json`, it says `yes — <what changed>`, the manual step is "quit and relaunch `claude`",
  and Step 5 doesn't mention `/clear` at all — the running process keeps the old ones through
  `/clear`. The old exception covered only "MCP servers or config" and was missed in practice: a
  putdown written right after disabling a plugin said `/clear`, and the next session still had it loaded.
- **putdown:** "What's in progress (resume here)" is described as the mid-task pointer (exact spot,
  state, next action), and a request to "leave a note for the next agent" goes into "Must address".
- **pickup:** checks the putdown's `## Environment state`, not only git. "Restart needed: yes" →
  compares the running `claude` process's start time (`ps -o lstart= -p $PPID`) with the putdown's;
  listed servers/processes are checked; manual steps it can't confirm are reported "not checked".
- **pickup:** the briefing gets a **Resume here** line (the putdown's in-progress items, kept
  specific), and Step 4 resumes them right after "Must address". Most putdowns are written mid-task
  to free context; that pointer used to be left out of the briefing.
- **Codex:** the same changes, in Codex terms (relaunch Codex rather than a new chat; pickup flags a
  restart it can't confirm instead of checking the process).
- Also checked, nothing changed: whether putdown has takenotes' old blind spot (no place for a
  clean success). A 5-run baseline on a mid-task putdown already kept the session's working check and
  flagged a change that was never run, 5/5 each.

## [0.11.4] — 2026-11-01

### Changed

- **skill-dict (Claude):** the "No git commits" rule assumed the library never lives in a git repo.
  It now says: if the library folder is its own git repo, commit (and push) library changes there
  whenever the user's instructions ask for it; never commit from the workspace folder above it; if
  the library isn't a repo, leave committing to the user. The Codex version keeps its own rule
  (always leave committing to the user); only its overlay's match text changed, and its built output
  is byte-identical.
- **skill-dict `check-updates` (Claude):** the official Claude plugin marketplace
  (`~/.claude/plugins/marketplaces/claude-plugins-official/`) is not a git checkout, so the old
  `git fetch` step failed there. It now compares each plugin's `installPath` (from
  `installed_plugins.json`) with the marketplace's copy, and checks externally sourced plugins by
  their pinned commit. Also: a long list of new upstream commits is not an update by itself (one
  marketplace's were all install-count bumps); compare the version fields.

## [0.11.3] — 2026-10-13

### Changed

- README copy: the opening line and the Session Continuity Loop description are now the same words
  as the cccccccharles.com/skills page ("Seven skills that I've built…", "Without this four-skill
  set…"), and every skill is described in three parts, **What it does / Why I built it / When to
  use it**, replacing the one-line tables. The loop paragraph also opens the bundle README. Docs only.

## [0.11.2] — 2026-10-13

### Changed

- **Install is per unit now.** INSTALL.md and the README show one self-contained line per unit
  (the Session Continuity Loop as one unit; newproject, skill-dict and grill-me each alone) for
  both tools: clone to a temp folder, copy, clean up. The clone-once flow stays as the alternative.
  New "Updating a copied install" note: re-running a line overwrites in place; remove the old
  folder first for a clean copy. `tests/install-oneliners.sh` runs all eight lines against a
  throwaway HOME in bash and zsh. Docs only; no skill content changed.

## [0.11.1] — 2026-10-13

### Changed

- **The four-skill set has a name, the Session Continuity Loop, and one order everywhere:**
  `openthreads` → `takenotes` → `putdown` → `pickup`. That is the order you meet them in a session
  — park work and notes as you go, put the session down, pick it back up — and the last step leads
  back to the first. Before this the README, INSTALL, the bundle README and the install commands
  listed the four in the order they were added, and the bundle README explained `putdown` and
  `pickup` first. Docs, install commands, `putdown`'s Step 0 announcement and its incomplete-set
  message now all use the name and the order. No description changed, so no trigger re-eval.
- Codex: rebuilt; the full 0.11.0 suite had passed 42/42 earlier the same day (see
  `tests/codex/RESULTS.md`); `openthreads`, `putdown` and `pickup` re-ran **22/22** after this wording
  change.

## [0.11.0] — 2026-10-12

### Changed

- **`/openthreads` keeps outcomes instead of deleting closed items.** `OPEN-THREADS.md` gains a
  fifth section, `## Closed`, at the bottom, with the same four groups as the open sections as
  `###` subheaders (empty ones stay). `done` / `close` now rewrites the line as the **outcome** —
  for a Decision, the decision made; for Work, what shipped and where it's logged (changelog,
  commit, file) — keeps the original `added` date and source, appends `, closed YYYY-MM-DD`, and
  moves it to the top of the matching Closed group. `reconcile` closes the same way, then **prunes**
  Closed lines older than 60 days (git history is the archive beyond that), and its delta line is
  now `openthreads: N closed, N added, N now due, N pruned`. `list` counts exclude Closed and end
  with one line, `Closed in the last 60 days: N`. `add` never touches Closed. Why: a deleted line
  left the next reader with no way to tell "done" from "dropped", and the outcome is the one thing
  worth keeping for a while.
- **`/pickup`** counts exclude Closed, and if anything was closed *after* the putdown being
  resumed (another surface, or by hand) it adds one line — `Closed since that putdown: N — <first
  outcome>` — and otherwise never mentions the section.
- **`/putdown`** reports the new delta format. `/takenotes` is unchanged. No description changed,
  so no trigger re-eval.
- Codex: the openthreads scenario now checks the five-section shape, the closed count in `list`,
  and that `done` produces an outcome line under Closed rather than a deletion. The first attempt
  passed that scenario 10/10 and then hit the ChatGPT plan's Codex usage limit before `putdown`
  ran; the full suite re-ran clean the next morning, 2026-10-13, **42/42** (see
  `tests/codex/RESULTS.md`).
- Review pass (medium) before shipping caught four wording defects, fixed in both versions:
  `pickup`'s "closed since that putdown" now compares dates (same-day closes can't be told from
  the putdown's own reconcile and are not reported); `reconcile` no longer inherits `done`'s
  "ask in one line" branch, which would stall a non-interactive putdown (it uses the putdown's own
  done line, marked `(outcome unconfirmed)`); `list` counts Closed by `closed` date, not raw lines,
  since pruning only happens in `reconcile`; and `add`'s duplicate check searches Closed by subject,
  because outcome lines don't repeat the task wording.

## [0.10.0] — 2026-10-12

### Added

- **`/openthreads`**, the fourth skill in the session-continuity set — a project's living to-do list,
  `OPEN-THREADS.md`, for everything pending that no single session owns: parked ideas, decisions
  waiting on the user, work no session has picked up yet, things waiting on outside parties. Four
  fixed sections; one dated line per item; closed items are deleted, not checked off (git is the
  archive). Modes: `add`, `done`, `list` (counted, with overdue and stale items flagged), and
  `reconcile`. It lives in `claude/session-continuity/` beside the other three because it only earns
  its keep when `/putdown` and `/pickup` know about it. Private repos keep the file at the repo root;
  public and Pages-served repos keep it in `~/.claude/putdowns/<project>/`, the same rule putdowns use.
- Codex version (`codex/openthreads/`, from `codex-overlays/openthreads.overlay`), an end-to-end
  scenario in `tests/codex/run_tests.py` (add, add, list, done — nine checks), and a 20-query trigger
  eval: 10/10 recall, 10/10 precision on the first pass ([eval-results.md](eval-results.md)).

### Changed

- **`/putdown` runs three skills, not two.** New Step 4.4 invokes `/openthreads reconcile` after the
  handoff is written and before the commit: it closes what the session finished and moves anything
  from "Immediate next steps" / "Blockers" / "Must address" that *won't* be picked up next session
  into the project list, so a parked item outlives the putdown that first mentioned it. Step 5 gets
  a labelled `openthreads:` delta line. Degrades the same way as with a missing `/takenotes`: if
  `/openthreads` isn't installed, the step is skipped and the report says so.
- **`/pickup` briefs an "Open threads" block** — counts per section, overdue items shown verbatim,
  the oldest open date — after "Blockers", so parked work resurfaces every fresh session without
  re-reading a fortnight of putdowns. Pickup only reads the file.
- **`/takenotes` routes to-dos to `/openthreads`.** A "remember to do X later" is a task, not a
  fact; the scope gate hands it to `/openthreads add` and stops (splitting a mixed request into its
  fact and its task). Harvest excludes pending work, and a `project_*` memory that is secretly a
  to-do list gets its tasks moved to `OPEN-THREADS.md` when reconciled.
- Skill descriptions for `/putdown`, `/pickup` and `/takenotes` are **unchanged**, so no trigger
  re-eval. Install commands, the set rule ("putdown, pickup, takenotes and openthreads go
  together"), and every skill count in README, INSTALL, the bundle README, `workspace/`, and
  MAINTAINING now say seven skills / four in the set.
- The `OPEN-THREADS.md` "Work" section is headed `Work waiting on the agent` in both versions, so a
  list kept in a repo shared between Claude Code and Codex has one shape.
- Codex: all seven skills rebuilt and re-run end to end, **41/41** (see `tests/codex/RESULTS.md`);
  spec check 62/63 (the known `skill-dict` miss). Two things the first run caught: the skill built
  its out-of-repo path from the full-path slug the notes store uses, where `pickup` would never look
  (the skill text now pins `<project-slug>` to the CWD basename, both versions); and Codex CLI
  0.160's automatic review rejects `putdown`'s push to `main` unless the user's words authorize it,
  so the test prompt now grants that approval the way a real user would.

## [0.9.2] — 2026-10-02

### Changed

- **`/putdown`, `/pickup` and `/takenotes` are now one required set**, not a pair plus an optional
  third. README, INSTALL.md and the session-continuity README now say all three go together, and every
  Claude install command copies all three. INSTALL.md's main command used to copy only the pair.
- **`/putdown` treats `/takenotes` as expected, both versions (Claude and Codex).** It still falls
  back to the reduced inline memory step if `/takenotes` is missing, but now says so up front
  (`takenotes isn't installed — the session-continuity set is putdown + pickup + takenotes`) instead of
  silently skipping the announcement. The skill descriptions are unchanged, so no trigger re-eval.
- Verified in Codex: putdown + pickup re-run 10/10. A partial install (no takenotes) shows Codex
  printing the incomplete-set warning in its own message.

## [0.9.1] — 2026-09-29

### Changed

- **Renamed the repo `charles-claude-skills` → `charles-agent-skills`**, since it now serves both
  Claude Code and Codex. GitHub redirects the old URLs, including `git clone` and raw file links.
- **Moved the Claude versions `skills/` → `claude/`**, beside `codex/`, so the two tools' folders are
  symmetric. Install commands changed accordingly. **Breaking:** old copy-paste commands that
  reference `skills/…` need `claude/…` instead (GitHub's redirect covers the repo name, not paths
  inside it).
- **README front page rewritten for both tools:** a pick-your-tool table, the folder layout, a note
  for agents installing on someone's behalf, and separate Claude and Codex install and evaluation
  sections.

### Fixed

- **Install commands, found by running the README's blocks verbatim in a fresh home folder:**
  - The Codex command `cp -r codex/*/ ~/.agents/skills/` **broke on macOS**: with a trailing
    slash, BSD `cp` copies each folder's *contents*, so all six skills merged into one heap. It now
    names the six folders explicitly.
  - The Claude commands assumed `~/.claude/skills/` already existed; they now `mkdir -p` it first
    (README, INSTALL.md and every per-skill README).

## [0.9.0] — 2026-09-29

### Added

- **OpenAI Codex versions of all six skills** in `codex/` (run as `$putdown`, `$pickup`, …). Codex
  uses the same open Agent Skills format; the Claude-only parts are swapped for Codex equivalents:
  - `AGENTS.md` in place of `CLAUDE.md`;
  - numbered chat questions in place of `AskUserQuestion`;
  - `/new` or a New chat in place of `/clear`;
  - the Codex plugin CLI for `skill-dict`;
  - Markdown notes plus a loader block in the global `AGENTS.md` for `takenotes`, since a skill
    can't write to Codex's own memory feature.
- **Generated, not hand-copied.** `skills/` stays the single source. `codex-overlays/` hold only what
  differs, and `scripts/build-codex.py` builds `codex/`. The build fails if a Claude edit breaks an
  overlay, or if Claude-only terms leak into a Codex version.
- **Tested in Codex.** `tests/codex/run_tests.py` runs every skill end to end through `codex exec`
  in a throwaway Codex home (30/30). `tests/codex/spec_check.py` checks the Agent Skills spec
  (53/54: `skill-dict`'s description lacks a when-not-to-use clause, in both versions). A behavior
  rubric showed a preference saved by `takenotes` being followed in a later, separate session.
  Details: `tests/codex/RESULTS.md`. Codex trigger accuracy is not measured; the published trigger
  numbers remain Claude Code only.
- The skills were first reviewed by Codex itself (read-only), which also surfaced the 0.8.2 fixes.

## [0.8.2] — 2026-09-29

### Fixed

Found by having OpenAI Codex review every skill for a Codex port, then verified one by one before fixing.

- **`/pickup` listed zero putdowns in repos without a `.putdowns/` folder.** In zsh an unmatched glob
  aborts the whole `ls`, so the local putdowns vanished too. Listing now uses `find`, sorts by the
  timestamp in the filename (not modification time, which a pull or checkout rewrites), and skips
  `MEMORY-INBOX.md`. The advertised timestamp argument now actually loads that putdown directly, and
  a branch with no upstream is reported instead of erroring.
- **`/putdown` made a second commit on every run.** It recorded the pushed SHA in the in-repo handoff
  after pushing, which needed another commit whose SHA was again one behind. The SHA now goes only in
  the local handoff file; the in-repo copy points at its own commit.
- **`/newproject` computed the wrong memory directory.** It stripped the leading `-` that Claude Code
  keeps (`/Users/a/x` → `-Users-a-x`). It also ran `git add -A`, which could commit a pre-existing
  folder's files unreviewed; it now stages the scaffold by name and asks about anything else.
- **`/grill-me`** suggested `jq` on a TOML file; the example now uses `package.json`.
- **`/skill-dict check-updates`** called itself read-only while running `git fetch`; reworded to what
  it guarantees (nothing installed changes).

## [0.8.1] — 2026-09-29

### Changed

- **`/putdown` + `/pickup` — a "Must address next session" section replaces hand-written pickup
  prompts.** Users were asking putdown for a separate prompt to paste into the next session, to be sure
  specific items got covered. That prompt lived only in chat (never saved or committed), and pickup's
  briefing shows just the first 1–3 next steps, so an item lower in the file could be read but never
  surfaced. Now putdown writes the must-happen items into the handoff file itself, the paste line is
  plain `/pickup`, and pickup echoes the section verbatim in its briefing (a **Must address:** line)
  and tracks those items first. Older putdowns without the section load unchanged. Descriptions
  unchanged, so no trigger re-eval.

## [0.8.0] — 2026-09-25

### Changed

- **`/takenotes` — fix claims now carry their proof, and get re-checked.** Prompted by a real
  failure: a memory recorded a script as "fixed, verified functionally" on one date; the script had a
  missing `import` and raised `NameError` on its first real call for 16 days, while `py_compile` kept
  passing and every session trusted the note. Three separately documented bugs recurred verbatim in the
  same project. The skill captured *claims* but no *evidence*, and nothing ever re-checked a claim.
  Four edits, no new top-level step (+62 lines):
  - **Step 0 memory format** — any memory asserting a fix, a capability, or "now works" carries a
    `**Verified by:** <command> → <result>` line, written only if that command was run this session;
    otherwise `NOT RUN — <what would settle it>`. Spells out what is *not* a run: `py_compile`, a
    linter, a successful `import`, a helper called in isolation. The run is the entry point on
    real-shaped input (`--dry-run`, `--help`, `/dev/null`, a one-item list).
  - **Step 3 item 4** — "do its paths exist?" becomes "do its claims still hold?": re-run stored
    `Verified by` commands for memories in areas the session touched, add one where missing, bounded to
    fast side-effect-free checks. A failed check is a finding.
  - **Step 4 recurrence gate** — grep memory for the failure's distinctive term before writing; a hit
    is a recurrence, marked `RECURRED <date>` in the memory's first lines rather than stacked as a second
    account. Then *know vs repeat*: a bug an agent will repeat regardless of knowing gets a named
    code-level guard as the memory's first "How to apply" line (or a CLAUDE.md gotcha when there is no
    code to guard).
  - **Step 5** — a required `Claims` block (`RAN` / `NOT RUN` / `RECURRED` lines), so an unmarked
    claim is visible by its absence, the same way the `Operational` block works.
- Tested with subagents against a sandbox reproducing the failure (planted `NameError` that passes
  `py_compile`, a memory claiming it verified, a documented recurring trap). 16-rep baseline on the
  prior skill caught the false claim 14/16; the two failures shared one shape (never ran the entry
  point, kept the stale claim, wrote "verify with `py_compile` + helper call" into a durable file).
  6/6 treatment reps ran the entry point, wrote `Verified by` lines, flagged the recurrence and named
  a guard first. Details in [eval-results.md](eval-results.md).
- Description unchanged, so prior trigger-accuracy numbers are unaffected.

## [0.7.0] — 2026-09-08

### Added

- **`workspace/` — the multi-project layout the skills were built for, now shippable.** Until now `/newproject` and `/takenotes` both *looked for* a memory fan-out helper that this repo never provided ("a user-supplied helper"). The folder closes that gap: `fanout-memory.sh` reads `$WORKSPACE_DIR`, derives the workspace's memory hub from it, symlinks every `user_*.md` and `feedback_*.md` from the hub into each project's memory directory, and appends the matching `MEMORY.md` index lines (idempotently; `project_*` and `reference_*` files are deliberately left local). `test-fanout.sh` proves it on the current machine in eight scenarios against a throwaway `HOME`. `CLAUDE.md.template` is an umbrella file with the `## Subprojects` heading `/newproject` appends to and five house rules. `README.md` is a copy-and-paste walkthrough that opens with a runbook section for a Claude agent setting someone else up: Terminal install, a hub-bootstrap prompt, a user-profile interview prompt, first project, optional global rules, optional web-session skills, the daily rhythm, and the gotchas.
- **`workspace/STACK.md` — the rest of the stack in install order.** Layer 2 (official plugins: superpowers, frontend-design, skill-creator), Layer 3 (optional: context-mode, Playwright MCP with its own browser profile, claude.ai connectors), and Layer 4 (patterns not to copy verbatim: hard-blocking hooks, a CLAUDE.md size reminder, language servers). Each entry has the exact `claude` CLI command and the reason it earns its place; versions pinned as of 2026-09-08.
- **`/grill-me`** — sixth published skill. A structured interrogator for plans, designs, and ideas that asks and never builds; keeps a resumable session file. Passed the 20-query trigger benchmark at 10/10 recall, 10/10 precision (LLM-as-judge variant) on 2026-09-08, after one description revision that added the resume-a-session trigger; frontmatter brought to the repo standard with `argument-hint` and `allowed-tools`. `snapshot.sh` now copies it from the local canonical source alongside `pickup` and `skill-dict`.

### Changed

- `/newproject` README and SKILL body, `INSTALL.md`, and the root `README.md` now point at the shipped helper instead of describing it as something you would write yourself. The root README also says where to point a Claude agent. No existing skill description changed, so prior trigger-accuracy numbers in [eval-results.md](eval-results.md) are unaffected.
- `INSTALL.md`'s uninstall line now includes `/takenotes` and `/grill-me`; 0.5.0 added `/takenotes` to the install steps but not the removal.
- `MAINTAINING.md`'s canonical-source table no longer claims `snapshot.sh` refreshes `/putdown` and `/takenotes`; both have been hand-maintained forks since 0.5.0 and the script's own header says so.

### Notes

- The helper depends on two observed Claude Code behaviors (memory at `~/.claude/projects/<slug>/memory/`, slug = absolute path with `/` → `-`). The guide says so plainly and names the two lines to change if a release moves them.
- `STACK.md` install commands are verified against the `claude` CLI on the release date; re-verify when Claude Code updates.

## [0.6.0] — 2026-08-22

### Added

- **`/takenotes` Step 3.5 — superseded-fact sweep.** The reconcile pass discovered its targets through the `MEMORY.md` index hooks, which left a blind spot: when a session changes a previously-true fact (a location, an employer, a vendor), the memory that *owns* the topic gets corrected, but a file that merely *mentions* the old fact — under a one-line hook that says nothing about it — never gets opened, so the stale claim survives every reconcile. Found in the author's own store, where a changed fact was corrected in the owning project's memory the day it happened yet sat wrong in the shared user profile for 19 days. Step 3.5 closes the gap: grep for the **old** term (not the topic — the topic also matches the freshly-corrected files) across the project's memory and, where one exists, the shared canonical store, then reconcile every hit. Historical mentions explicitly recorded as superseded are kept; only the old fact asserted as *current* is stale.

## [0.5.0] — 2026-08-03

### Added

- **`/takenotes`** — a third skill in `skills/session-continuity/`, optional and independent of the `/putdown` + `/pickup` pair. Where a putdown carries *session state* forward (and goes stale the moment you act on it), `/takenotes` writes what a session *learned* into permanent storage: typed memory, `CLAUDE.md`, or a `docs/` file. Three passes — **harvest** the session, **reconcile** what's already stored against what this session established, **route** each finding to where it belongs. The reconcile pass is the part nothing else does: a memory saying *"do not add a webhook receiver, the vendor cannot call out"* doesn't just sit there being outdated, it argues a future session out of work you already shipped. It also guards `CLAUDE.md` — anything over ~15 lines becomes a `docs/` spoke with a descriptive pointer, regardless of the file's current length, because a block that fits under any cap still costs context on every session start.

### Changed

- **`/putdown` now chains to `/takenotes` when it's installed.** Its Steps 2–3 invoke `/takenotes` instead of doing memory updates inline, so a single `/putdown` gets the full harvest-and-reconcile before the handoff is written — and the commit in Step 4.5 sweeps up whatever it wrote. A new **Step 0** announces both skills and their order before any work starts, and Step 5 reports `/takenotes`' result on its own labelled line (explicitly saying so when nothing durable was found, since a silent absence looks like a skipped step).
- **`/putdown` degrades gracefully without `/takenotes`.** If the skill isn't installed it falls back to a reduced inline memory step — no reconcile pass, but functional. Neither skill hard-depends on the other, and `/takenotes` can be installed or removed later without touching `/putdown`.
- **`/putdown`'s description no longer omits the memory step.** It previously described only the handoff and the commit/push, which risked an agent following the description and skipping Steps 2–3 entirely — the exact failure mode Anthropic's skill-authoring guidance warns about when a description summarises the workflow.

### Notes

- `/takenotes` passed the same 20-query trigger-accuracy benchmark as the other four skills — 100% precision, 100% recall — and was additionally validated behaviourally against a poisoned-memory sandbox. Both are documented in [eval-results.md](eval-results.md).
- The public `/takenotes` is a **parameterised fork**, hand-maintained like `/newproject` rather than auto-snapshotted. The author's local copy is coupled to a specific shared-memory layout (a canonical store with symlinks fanned into each project); the public version treats that as an optional pattern it detects rather than a requirement.

## [0.4.0] — 2026-06-13

### Changed (breaking: storage path)

- **Handoff files moved from `.checkpoints/` → `.putdowns/` and the word "checkpoint" is retired.** The 0.3.0 rename freed the command names but left the files still called "checkpoints," which kept the old term in play and risked the same confusion with the built-in `/checkpoint`/`/rewind` feature. The handoff files a session produces are now called **putdowns**, stored in `~/.claude/putdowns/<project>/` locally and `.putdowns/` inside a repo. The file format is unchanged. To migrate an existing install: `mv ~/.claude/checkpoints ~/.claude/putdowns` (local store), and in any repo that has committed handoffs, `git mv .checkpoints .putdowns`. The skills still read a stray `.checkpoints/` folder if they encounter one, so nothing breaks if you migrate gradually.

## [0.3.0] — 2026-06-12

### Changed (breaking: skill names)

- **Session-continuity pair renamed: `/checkpoint` → `/putdown` and `/resume` → `/pickup`.** The old names collide with Claude Code **built-in** commands for every user: `/resume` is the built-in conversation-resume picker, and `/checkpoint` is a built-in alias for `/rewind`. Custom skills currently shadow those built-ins (locking you out of them), and updates to Claude Code can silently flip that precedence ([anthropics/claude-code#33080](https://github.com/anthropics/claude-code/issues/33080)). The handoff FILES are unchanged — still timestamped markdown in `~/.claude/checkpoints/<project>/` — so existing checkpoints keep working after the rename. To migrate an existing install: `mv ~/.claude/skills/checkpoint ~/.claude/skills/putdown && mv ~/.claude/skills/resume ~/.claude/skills/pickup` then re-copy the SKILL.md files from this release.
- **`/putdown` now ends the session cleanly: it commits and pushes all session work.** After writing the handoff file it reviews the changed-file list (with a secrets gate — `.env*`, keys, and credential files are never staged), commits everything with a descriptive message, and pushes if a remote exists, reporting the pushed SHA or a prominent warning on failure. In private repos it also copies the handoff into the repo's `.checkpoints/` folder so cloud sessions (Claude Code on the web) can read it; public and Pages-served repos skip the in-repo copy so session notes are never published.
- **`/pickup` is now cross-surface aware.** It starts with `git fetch` and flags when origin is ahead (work pushed from another surface, e.g. Claude Code on the web), and searches both `~/.claude/checkpoints/<project>/` and the repo's `.checkpoints/`, deduplicating by timestamp.

## [0.2.0] — 2026-06-08

### Changed

- **`/checkpoint`**: the post-save "free the context window" reminder is now surface-aware. It detects the running surface via `CLAUDE_CODE_ENTRYPOINT` and gives the correct instruction: in the **terminal CLI** (standalone or VSCode's integrated terminal) `/clear` genuinely frees context, so it now recommends `/clear` → `/resume` instead of closing the window; the window-closing dance is reserved for the **VSCode visual-editor panel** and other GUI surfaces where `/clear` doesn't reliably reset context. Previously the skill told every user to close the window, which was only correct for the visual editor. The MCP-servers-added-this-session exception (full process restart required) is preserved for the CLI path.

## [0.1.0] — 2026-05-13

### Added

- **Session-continuity pair**: `/checkpoint` + `/resume` (must install together — they read/write the same handoff files). Lives in `skills/session-continuity/` so the pair stays together structurally.
- **`/newproject`** (parameterized for general use): bootstrap a workspace project under `$WORKSPACE_DIR` (default `~/projects/`). Optional fan-out memory integration; optional umbrella file update.
- **`/skill-dict`**: manage a personal catalog of installed Claude Code skills. Five subcommands: `list`, `show <name>`, `sync`, `add <name>`, `check-updates`. Subcommand details live in `skills/skill-dict/references/`.
- Evaluated against Anthropic's `writing-skills` + `skill-creator` rubric:
  - 18-rule static review (description quality, frontmatter, length, structure, anti-patterns).
  - skill-creator's description-optimization benchmark eval: 20 trigger queries per skill, LLM-as-judge scoring.
  - Results: 100% precision and 100% recall on all four skills. Full report in `eval-results.md`.
- Resume-builder docs: top-level `README.md`, per-skill `README.md`s, `INSTALL.md`, `CONTRIBUTING.md`, MIT `LICENSE` (root + per-skill).
- `MAINTAINING.md` — release workflow documentation (how to push edits, add a new skill, run the eval, verify sanitization).
- `scripts/snapshot.sh` — release helper that copies the canonical local skills into this repo with personal-path sanitization.

### Notes

- The repo is a **one-way snapshot** of the maintainer's local skills at `~/.claude/skills/<name>/`. Local versions are canonical; the snapshot script refreshes the repo copies for each release.
- `/newproject` is the only skill that diverges between local and public — the local version is hard-coded to the `~/CLAUDE/` workspace convention; the public version is parameterized.
