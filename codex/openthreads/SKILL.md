---
name: openthreads
description: Keeps a project's living to-do list — OPEN-THREADS.md — of everything pending that no single session owns. Use when the user says "openthreads", "add this to the open threads", "what's still open", "mark X done", or parks an idea to come back to later; also invoked by $putdown to reconcile the list at session end. Do NOT use for in-session task tracking (that is the plan tool), for durable facts or preferences (that is $takenotes), or for personal reminders that don't need this repo open (those belong in a personal task manager, not the repo).
---

> **Codex version.** Invoke with `$openthreads`, optionally followed by a mode (`$openthreads add <text>`,
> `$openthreads done <text>`, `$openthreads list`, `$openthreads reconcile`). Paths below use `$CODEX_DIR`,
> meaning `${CODEX_HOME:-$HOME/.codex}`. The file format is shared with the Claude Code version of this
> skill, so a list kept in a repo is read and edited by either tool.

# $openthreads — The project's living to-do list

A putdown records one session's next steps. Notes record facts. Neither holds **the project's
backlog**: the ideas parked mid-session, the decisions still waiting on the user, the work that no
session has picked up yet. Those lived in people's heads and in open terminal windows. Now they
live in one file per project, `OPEN-THREADS.md`, which `$pickup` reads every fresh session so the
user gets the "oh right, that" moment without re-reading a fortnight of putdowns.

## The file

**Location.** `<repo root>/OPEN-THREADS.md` for a private repo (git-tracked, so other machines and
web sessions see it and `git log` is its history). For a **public** repo or a GitHub-Pages-served
one, the file would be published — keep it at `$CODEX_DIR/putdowns/<project-slug>/OPEN-THREADS.md`
instead, the same rule and the same folder `$putdown` already uses for that case. `<project-slug>`
is exactly what `$putdown` names its folder: the **basename** of the CWD (`my-app`), or the slug the
user passed — **not** the full-path slug the `$takenotes` notes store uses, or `$pickup` won't find
the file. Non-git folders: the folder root. Check visibility the way `$putdown` does
(`gh repo view --json visibility`, or the project `AGENTS.md`); if you still can't tell, use the
`$CODEX_DIR/putdowns/` location and say so — a to-do
list that stays out of a repo is a small loss, one that gets published is not. Those rules place a
**new** file. A file that already exists, at either place, stays where it is: never move it on your
own. If it sits in a repo that may be public, say so in one line and let the user move it.

**Shape.** `##` is an **area** (a part of the work that never finishes, a lane), `###` is a
**project** inside it (work with a finish line), and each `- [ ]` line is a **task**. Most folders
are one area named after the project (`## my-app`), with `###` for whatever the project calls its
parts (by component, by store, by customer). A folder that holds several lanes (an app and its
marketing site, say) gets one `##` each; add one when the user names a new lane or a task clearly
belongs to none. Tasks that belong to the area but to no project ("loose" tasks) sit directly under
the `##`, before any `###`. A project with no open task is omitted. Last comes one `## Closed`
section.

```markdown
# Open threads — <project>

<2–3 lines: what this file is, who maintains it (openthreads / putdown / pickup); closed items move
to Closed, rewritten as the outcome, and are pruned after 60 days.>

## <Area>
- [ ] T-12 <loose task> — Not Started · waiting on you · due YYYY-MM-DD · added YYYY-MM-DD (<source>)
  <optional details, indented two spaces, plain text>

### <Project>
- [ ] T-13 <task> — In Progress · waiting on the agent · added YYYY-MM-DD (<source>)
- [ ] T-15 <task> — Not Started · waiting on <outside party> · added YYYY-MM-DD (<source>)

## Closed
Outcomes, newest first, kept 60 days.
- [x] T-9 <Area> › <Project>: <outcome> — added YYYY-MM-DD (<source>), closed YYYY-MM-DD
- [x] T-8 <Area>: <outcome of a loose task> — added YYYY-MM-DD (<source>), closed YYYY-MM-DD
```

**Every task has a short ID** right after the checkbox: `T-<n>`. `add` gives a new task 1 + the
highest number anywhere in the file (open or Closed); a number is never reused or renumbered, and
converting an old-layout file assigns `T-1`, `T-2`, … top to bottom. The user can then refer to a
task by it ("do T-17", "what's blocking T-4?") instead of restating the topic: find the line by that
ID, quote its headline back in one line so a wrong number is caught, then act. The ID is unique
within the file, which is all a folder needs.

**The headline.** Between the ID and the ` — ` comes a **headline**: what the task is, in plain words,
≤ ~8 words / 55 characters, no file paths or backticks ("Stop the website showing private files", not
"Switch Pages from main to an Actions artifact deploy"). The detail — the why, the paths, the exact
original wording — goes in the indented details underneath, never lost. A headline the user typed
is kept when it fits; a longer one becomes a headline with their words moved into the details.

**One line per open task**, fields separated by ` · ` after the ` — `, in this order (after the ID):

1. **status** — `Not Started` or `In Progress` (a `Done` task is a Closed line, never an open one)
2. **whose turn** — `waiting on you` (the user), `waiting on the agent`, or `waiting on <outside
   party>` (a vendor, a person, a reviewer). This replaces the old "Decisions / Work / Outside"
   sections: the same information rides on the task, so one area's work stays together.
3. **due** — `due YYYY-MM-DD`, only when there is a deadline
4. **added** — `added YYYY-MM-DD (<source>)`, always; source is `user`, `session`, `putdown`, or a
   note filename

The **details** (context paragraph) go on the next line(s), indented two spaces, plain text: the
why, the file paths, the gate it waits behind, the full original wording. No HTML anywhere in the file (some
Markdown editors strip it on save).

**Area order.** The order the areas already have in the file; a new area goes last, before
`## Closed`.

**Closed items are not deleted and not just ticked.** They move under **Closed**, rewritten as the
**outcome**, newest first, prefixed with where they came from (`<Area> › <Project>:` or `<Area>:`).
The outcome is not the original task text. For a decision it is the decision made. For work it is
what shipped and where it is logged (the changelog entry, the commit, the file). The original
`added` date and source are kept; `closed` is the day it closed. The section is a 60-day window:
`reconcile` prunes lines whose `closed` date is older than that (delete them — git history is the
archive beyond that), so the file never turns into a changelog.

**Old-layout files.** A file still in the earlier shape — fixed sections `## Due now /
time-sensitive`, `## Decisions waiting on you`, `## Work waiting on the agent`, `## Waiting on outside
parties`, then `## Closed` with four `###` groups — is converted on first touch by any mode, before
anything else:

- a single `##` named after the project, holding the old `###` subgroups as projects; items with no
  subgroup become loose tasks;
- each item gets an ID (`T-1`, `T-2`, … top to bottom) and a headline, with its old text kept in the
  details;
- each item's whose turn comes from its old section: Decisions → `waiting on you`, Work →
  `waiting on the agent`, Outside → `waiting on <the party named in the line>`, Due now →
  `waiting on you` if it needs the user, else `waiting on the agent`; its `due` and
  `added (source)` are kept; status is `Not Started` unless the line says it is in progress;
- old Closed lines are kept verbatim under the new `## Closed` (they predate the new shape);
- say in one line that the file was converted. Convert once; never convert a file already in the
  new shape.

**What belongs here vs elsewhere:**

| It is… | Goes to |
|---|---|
| Work, a decision, or an idea for *this project* that needs the repo open | **this file** |
| The next step of the thread *currently being worked* | the putdown's "Immediate next steps" — it comes here only if it won't be picked up next session |
| What to do *right now*, within this session | the plan tool (`update_plan`) or a checklist in chat, never this file |
| A fact, a preference, a dead end, how a tool behaves | `$takenotes` → a note or AGENTS.md |
| A personal reminder that needs no repo (buy, call, book) | the user's own task manager — say so, don't add it |

## Modes

Pick from the argument or from what the user said. When nothing matches, **list**. Every mode
converts an old-layout file first (above).

### `add <text>` — park something

1. Locate the file (above). If it doesn't exist, create it with the header, one `##` named after the
   project and an empty `## Closed`, and say so — do not ask permission for
   a file whose whole point is to exist.
2. Choose the **area** (the one `##` most folders have; when there are several, the one the subject
   belongs to) and the **project**: the `###` whose name matches, a new `###` when the item clearly
   starts a piece of work with a finish line, or no project (loose task) for a one-off. Choose
   **whose turn**: a question only the user can answer → `waiting on you`; something another
   party must do → `waiting on <party>`; everything else → `waiting on the agent`. A deadline → `due`.
   Status `Not Started`. `add` never writes to Closed.
3. Give it the next ID. Write a plain-words **headline** on the line, and the **concrete** detail — file paths, the command,
   the gate it waits behind, the user's own words where they gave any — in the indented details. Date it today;
   source `user` if they asked, `session` if you are parking something you noticed. "Add an idea
   for later" is a task with the idea stated plainly; it does not need to be actionable yet.
4. Before writing, `grep -i` the file for the item's distinctive term. A hit in an open line means
   update that line, not add a twin. Then check Closed for the same *subject* — closed lines are
   outcomes, so the task's wording may not recur; search its nouns (the file, the vendor, the
   question). A hit there means it was done or decided before — say so, quote the outcome, and add
   the new line anyway if the user still wants it.
5. Confirm in one line: the ID, area › project it landed in, whose turn, and the text as written.

### `done <text>` / `close <text>` — retire something

1. Find the matching open line(s) by ID or distinctive term (Closed is not searched). One match → take
   it. Several → show them and ask which. None → say so; don't guess.
2. **Rewrite it as the outcome**, not the task: for a decision, the decision that was made; for
   work, what shipped and where it is logged (changelog, commit, file); for an outside party,
   what came back. Use what the user said, or what you did this session; if neither tells you the
   outcome, ask in one line rather than inventing one. Keep the original `— added YYYY-MM-DD
   (<source>)` and append `, closed YYYY-MM-DD` (today).
3. Move it: delete the open line (and its details), insert the rewritten line as the **first** line
   under `## Closed`, keeping its ID and prefixed `<Area> › <Project>:` (or `<Area>:`). If that emptied
   a `###`, remove the heading.
4. If the task was a decision and the user just made it, the decision itself may be worth a note
   or an AGENTS.md line — mention that, don't do it unasked.
5. Confirm with the closed line as written, so a wrong match or a wrong outcome is visible
   immediately.

### `list` / no argument — what's open

Read the file and print the open tasks **grouped by area → project**, in file order, each line with
its status and whose turn. Before them, one line of counts:
`N open — In Progress X · waiting on you Y · waiting on the agent Z · outside W`. Then flag,
inline:

- `due YYYY-MM-DD` in the past → prefix the line **OVERDUE**.
- `added` more than 60 days ago → suffix `(open 9 weeks)`. Old is information, not shame: the user
  decides whether it's still wanted. If several are old, close with one line offering to prune.

After the areas, one line: `Closed in the last 60 days: N` — count only the `- [x]` lines whose
`closed` date falls within the last 60 days (pruning happens in `reconcile`, so older lines may
still be present). The count only, not the lines; the user opens the file if they want the
outcomes.

Keep it to the file's content. Do not reorder, rewrite, or "tidy" items while listing (converting an
old-layout file is the one exception).

### `reconcile` — called by `$putdown`, or when the user asks

The list is only trustworthy if something checks it against reality at session end.

1. **Close what this session finished.** For each open task, ask whether the session did it (the
   putdown's "What's done this session" is the checklist). Move each one to Closed, rewritten as
   the outcome, exactly as `done` does — the putdown and the session tell you what shipped and
   where it's logged. Unlike `done`, never stop to ask here: `reconcile` runs inside `$putdown` with
   no one waiting to answer. If the outcome isn't clear from the putdown or the session, use the
   putdown's own "What's done" line as the outcome and suffix it `(outcome unconfirmed)`; if you
   can't tell whether a task was finished at all, leave it open. A task the session **started** but
   didn't finish becomes `In Progress`; one the session handed to the user flips to
   `waiting on you`.
2. **Add what's left over.** From the putdown's "Immediate next steps", "Blockers / open questions",
   and "Must address next session": anything that **will not be picked up next session** comes here
   (dated today, source `putdown`), placed by area › project as `add` does. Items that *will* be
   picked up stay only in the putdown — the two files must not say the same thing twice. Routine
   next steps of the live thread stay out.
3. **Prune Closed.** Delete every `- [x]` line whose `closed` date is more than 60 days ago. Git is
   the archive; the file is not.
4. **Report the delta**, not the file: `openthreads: 2 done, 3 added, 1 started, 0 pruned`. Zero
   across the board is a fine answer; say it rather than omitting the line.

`reconcile` never commits — `$putdown` commits right after it and sweeps the file up. Mid-session,
`add` and `done` also leave the file for `$putdown` (or the user) to commit, unless asked.

## Notes on judgment

- **Concrete or useless — in the details.** "Fix the nav" dies here. The headline says it plainly
  ("Give the settings pages a nav entry"); the details say "The settings pages (4 of them) have no
  nav entry — add one to `nav.config.ts`", which survives a month and still means something.
- **Outcomes, not echoes.** A closed line that repeats the task ("settings nav — done") tells the
  next reader nothing. "Settings pages got a nav entry in `nav.config.ts`, commit `a1b2c3d`" does. If you can't say what happened, you don't know it's closed.
- **One copy.** If a task exists as a note, a putdown "Must address" line, *and* here, the next
  agent can't tell which is current. A to-do belongs here; a note that is secretly a to-do
  (`project_x` with "still needs a reply") should move here when `$takenotes` next touches it.
- **Whose turn is a fact, not a nudge.** Listing a task that has waited six weeks on the user is
  reporting; adding "please decide" is not your call. Put the recommended answer in the context
  paragraph where you have one and leave it.
- **Don't invent tasks.** Reconcile pulls from the putdown you just wrote and the session you just
  had — never from what "a project like this probably needs".
- **The file is the user's once seeded.** They edit it by hand. Read before writing; merge, never
  regenerate. That includes Closed: never reorder it, and never prune by hand outside `reconcile`.
