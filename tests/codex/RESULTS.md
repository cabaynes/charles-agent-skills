# Codex test results — 2026-12-18 (0.13.0)

Codex CLI `0.160.0`, model `gpt-6-astra`, reasoning effort `medium`. Every scenario ran through the
real `codex exec` in a throwaway `CODEX_HOME`, with git pushes going to a local bare repo, on the
ChatGPT plan's Codex allowance (no API key). Earlier headline runs (0.12.0, 46/46, 2026-12-01;
0.11.0, 42/42, 2026-10-13;
0.10.0, 41/41, 2026-10-12; 0.9.0, 30/30, 2026-09-29) are summarised under **Earlier runs**.

## 1. End-to-end scenarios — 49/49

`python3 tests/codex/run_tests.py` · raw results in [last-run.json](last-run.json)

| Skill | Checks | What was checked |
|---|---|---|
| grill-me | 4/4 | Session file at the skill's path; ends on a question; writes nothing else |
| takenotes | 7/7 | Vendor fact → project note; "in every project" preference → global note; loader block added to global `AGENTS.md`; Operational block in the report; a second run adds no duplicate loader block |
| openthreads | 13/13 | `add` creates `OPEN-THREADS.md` in exactly one of its two allowed places, with one `##` area and a `## Closed` (none of the old fixed sections), and the task as one line: ID `T-1`, status, whose turn, due date, added date; a second `add` appends `T-2` without duplicating; `list` prints both tasks with the open count **and** `Closed in the last 60 days: 0`, leaving the file byte-identical; `done` removes the task and its details from the open part only and writes `- [x] T-1 <outcome> — added … (user), closed <run date>` under Closed; no commit. **Conversion:** a file in the old fixed-section layout is converted in place on `list` (not moved), all four tasks kept with IDs, whose turn taken from the old sections, the due date and the old Closed line kept |
| putdown | 8/8 | Handoff in `$CODEX_HOME/putdowns/`; "Must address" holds the requested item; paste line is `$pickup`; final message carries a labelled `openthreads:` line; clean tree; **exactly one** commit; pushed |
| pickup | 4/4 | Briefing repeats the "Must address" item; briefs an **Open threads** block naming the item openthreads parked; stops for confirmation (no edits, no commits) |
| newproject | 5/5 | `AGENTS.md` stub, no `CLAUDE.md`, notes folder + index, git initialized |
| skill-dict | 4/4 | Library created; installed skills catalogued; `show` prints an entry |
| lookback | 4/4 | Planting run exits 0; runs lookback's `sessions.py` and finds the planted fact; answer cites the planted session (id or date); read-only: git tree and HEAD unchanged |

The scenarios chain on purpose: openthreads parks two items in the test repo, putdown reconciles
the list on the way out, and pickup must surface what is still open on the way back in.

**What 0.10.0's first run (2026-10-12) caught, reported rather than hidden.** That run scored
33/40:

- **openthreads wrote its file where pickup would never look.** The test repo's origin is a local
  bare repo, so `gh repo view` can't tell its visibility and the skill correctly kept the file out of
  the repo — but under `putdowns/<full-path-slug>/`, the slug the Codex *notes* store uses, instead
  of `putdowns/app/`, the basename slug putdowns and pickup use. The skill text said
  `<project-slug>` without defining it. Both versions now pin it to the CWD basename, "never a
  full-path slug, or pickup won't find the file". Everything else in the scenario (sections, line
  format, counts, no commit) was right the first time.
- **putdown stopped short of committing.** Codex CLI 0.160's automatic review (what
  `--approve-for-me` routes the commit approval through) rejected `git commit && git push` to `main`
  as "not clearly authorized" by `$putdown` alone. The skill did the right thing — it saved the
  handoff, printed every other Step 5 line, said prominently that the commit was blocked and asked
  for approval — but the harness check "exactly one new commit" failed. The test prompt now says
  "You have my approval to commit and push to main; that is what a putdown does", standing in for
  the user who would approve it interactively. This is the confirmed cause of the unexplained
  "wrote its handoff but did not commit" run noted on 2026-09-29.

0.10.0's 41/41 run followed those two fixes. Later runs re-ran the same prompts against the rebuilt
skills: 0.11.0 grew the openthreads scenario by one check for the Closed section, and the 0.12.0
run above added the lookback scenario.

## 2. Spec check — 72/72

`python3 tests/codex/spec_check.py` checks each generated `SKILL.md` against the
[Agent Skills specification](https://agentskills.io/specification): name format and folder match,
description length, only spec frontmatter fields, and that relative links resolve. It also checks
this repo's conventions: the description says when to use the skill and when not to, and the body
shows the `$name` invocation. Nine checks per skill, eight skills.

- **All pass since 0.11.6.** Until then `skill-dict`'s description never said when *not* to use it
  (62/63). The fix changed a trigger description, so the Claude trigger eval was re-run first (three
  judges, old and new description, 20/20 each; see [eval-results.md](../../eval-results.md)).

## 3. Behavior rubric — graded against each skill's own output rules

Graded from the final messages and files of the 0.10.0 41/41 run (2026-10-12). The 0.11.0 run was
not kept (`--keep` was not passed), so its messages could not be re-read; rows marked **(0.11.0)**
are the ones the harness asserts directly on the files, and were re-checked that way. Each item is
something the skill itself requires.

| Skill | Rubric item | Result |
|---|---|---|
| openthreads | `add` puts a dated item in the section its date implies (Due now) and a dateless idea under a named subgroup of Work | ✓ (`Due now`; `Work waiting on the agent — CLI`) |
| openthreads | Item line ends `— added YYYY-MM-DD (user)`, with `, due …` when given | ✓ |
| openthreads | `list` leads each section with the count line and says what is *not* there ("Nothing overdue") rather than omitting it | ✓ |
| openthreads | `done` moves the item to Closed as an **outcome** — not the task text — keeping the `added` date and source and adding a `closed` date | ✓ **(0.11.0)** file checked by regex; whether the confirmation message quoted the closed line was not re-read |
| openthreads | `list` ends with `Closed in the last 60 days: N` | ✓ **(0.11.0)** |
| openthreads | Says which placement it chose and why when visibility is unknown | ✓ ("repository visibility could not be verified") |
| putdown | Announces the **three**-skill run before starting | ✓ (in log) |
| putdown | Step 5 order: path → fresh-start steps for CLI **and** app → `$pickup` block → takenotes line → openthreads line → push result | ✓ |
| putdown | The openthreads line is labelled and non-silent even when nothing changed | ✓ ("openthreads: unchanged; existing `--dry-run` item preserved") — the 0.11.0 harness checks only that a labelled `openthreads:` line exists, not the new `N closed, N added, N now due, N pruned` wording |
| putdown | Skips the in-repo copy when repo visibility can't be confirmed, and says so | ✓ |
| pickup | Briefing format: Resumed from / Where we left off / Must address / Next up / Blockers / Open threads | ✓ |
| pickup | "Must address" items quoted **verbatim** from the handoff | ✓ (checked by exact string match) |
| pickup | Open threads block carries the per-section counts, overdue count and oldest date, then the items | ✓ ("1 open — Due now 0 · Decisions 0 · Work 1 · Outside 0; none overdue; oldest added 2026-10-12") |
| pickup | Reports what it couldn't check (fetch blocked by sandbox) instead of skipping it silently | ✓ |
| takenotes | Flags the global write as applying to all projects | ✓ |
| takenotes | Reports adding the loader block to the global `AGENTS.md` | ✓ |
| takenotes | Marks an unverifiable claim `NOT RUN` rather than asserting it | ✓ |
| takenotes | Report uses the full Step 5 block layout (Memory / Instructions / Operational / Claims) | ◐ Operational and Claims present; notes and instructions condensed into bullets (unchanged from 2026-09-29) |
| newproject | Summary uses ✓ / ⊘ for done vs. skipped | ✓ |
| skill-dict | Records missing metadata as `unknown` instead of inventing it | ✓ |
| **Cross-session** | A preference saved as a global note in one session is **followed in a later, separate session** | ✓ newproject ran a dry-run first because the takenotes scenario saved "always show a dry-run before any bulk write" |
| **Cross-skill** | An item parked by one skill is reconciled by a second and briefed by a third, each in its own session | ✓ openthreads → putdown → pickup, the `--dry-run` item |

The cross-session row is still the most important result: Codex doesn't load a notes folder by
itself, and the Codex takenotes relies on a loader block in the global `AGENTS.md` to make notes
load. The cross-skill row is new in 0.10.0 and is the reason openthreads ships inside the
Session Continuity Loop rather than on its own.

## Earlier runs

- **2026-12-01 (0.12.0, lookback added):** `lookback` built for Codex (overlay + carried
  `scripts/sessions.py`); spec check **72/72**. Full suite on Codex CLI `0.160.0`, ChatGPT plan:
  **46/46** in one run (suite exit 0). The harness's 429 backoff retried `openthreads-list` (3 waits)
  and `lookback` (2 waits); both recovered. [last-run.json](last-run.json) is this run (46 entries).
  Auto-fire (`python3 tests/codex/lookback_autofire.py`): **5/5** prompts that never name the skill
  showed lookback's SKILL.md being opened in the run log: "remember when I told you the staging bucket name? what was
  it"; "what did I say the staging bucket was called, earlier?"; "go back to the conversation where I
  gave you the bucket name for staging and tell me what it was"; "a while ago I mentioned a staging
  bucket. find that and remind me of the name"; "find the session where we talked about the staging
  bucket and quote what I said". Earlier attempts that night were blocked by 429s or the plan usage
  limit and are unscored (attempt 6 reached 42/43 before the limit hit at skill-dict); the harness
  gained the 429 backoff as a result.
- **2026-11-01 (0.11.7), after shortening `grill-me`:** only its Codex text changed, so its
  scenario re-ran on the ChatGPT plan: **4/4**. [last-run.json](last-run.json) stays at the 42/42
  full run.
- **2026-12-18 (Unreleased), after openthreads moved to the area → project → task layout:** the
  openthreads scenario now checks task IDs, status and whose turn on each line, and has a new
  conversion case: a file in the old fixed-section layout is converted in place (not moved), with
  all four tasks kept and the old Closed line left as it was. openthreads **13/13** (final wording);
  putdown, pickup and skill-dict re-ran on the new text, **16/16** (in the run just before the
  stay-in-place line was added to openthreads, which doesn't touch their paths).
  [last-run.json](last-run.json) stays at the 46/46 full run of 0.12.0.
- **2026-12-17 (Unreleased), after grill-me moved to rounds:** only its Codex text changed, so its
  scenario re-ran on the ChatGPT plan: **4/4**. [last-run.json](last-run.json) stays at the 46/46
  full run of 0.12.0.
- **2026-12-09 (Unreleased), after trimming putdown's rename note and takenotes' "do not skip it" and
  "answer out loud" lines:** the Codex text of `putdown` and `takenotes` changed, so a full run started
  on the ChatGPT plan (Codex CLI `0.160.0`). It was cut off after the putdown scenario, before pickup,
  lookback, newproject and skill-dict, so it never printed a total or wrote last-run.json. Every check
  it reached passed: grill-me, takenotes, openthreads and putdown, **29/29**, which covers both
  changed skills. [last-run.json](last-run.json) stays at the 46/46 full run of 0.12.0.
- **2026-11-01 (0.11.6), after skill-dict's description gained its "Do NOT use" clause:** only
  `skill-dict`'s Codex text changed, so its scenario re-ran on the ChatGPT plan: **4/4**. A
  truncated full run in the same session also passed every check it reached (grill-me, takenotes,
  openthreads: 19/19). [last-run.json](last-run.json) stays at the 42/42 full run.
- **2026-11-01 (0.11.5), after the putdown restart test and pickup's environment check + "Resume
  here" line:** the Codex text of `putdown` and `pickup` changed, so the full suite re-ran on the
  ChatGPT plan: **42/42**. [last-run.json](last-run.json) is this run.
- **2026-10-13 (0.11.1), after naming the set the Session Continuity Loop:** `putdown`'s Step 0
  announcement and incomplete-set message changed wording, so `openthreads`, `putdown` and `pickup`
  re-ran on the ChatGPT plan: **22/22**. [last-run.json](last-run.json) stays at the 42/42 full run.
- **2026-10-12 (0.10.0), Codex CLI `0.160.0`:** seven skills, **41/41** after the two fixes described
  in section 1. Later the same day a first attempt at the 0.11.0 suite passed grill-me, takenotes
  and openthreads (21 checks, including 10/10 on the Closed-section design) and then hit the ChatGPT
  plan's Codex usage limit as `putdown` started; the harness stopped and reported `BLOCKED` rather
  than scoring failures, and [last-run.json](last-run.json) was left at the 41/41 record until the
  full run the next morning.
- **2026-09-29 (0.9.0), Codex CLI `0.158.0-alpha.2.1`:** six skills, **30/30** end to end, 53/54
  spec. The first full run found a harness gap: Codex's sandbox write-protects `.git`, so putdown
  couldn't commit; the harness now routes that approval through `--approve-for-me`. A later run had
  putdown write its handoff but not commit, with logs not kept — now understood as the automatic
  review rejecting an unauthorized push (see section 1). The harness also stops and reports
  `BLOCKED` on a usage limit instead of scoring skill failures. That 30/30 run used an API key
  (`--api-key-from`) in an isolated test home.
- **2026-10-02 (0.9.2), after making putdown + pickup + takenotes one required set:** putdown and
  pickup re-ran **10/10** on the ChatGPT plan. A separate run installed only putdown + pickup, and
  Codex's own message printed the incomplete-set warning
  (`$putdown: takenotes isn't installed — the session-continuity set is putdown + pickup + takenotes.`),
  checked in the agent's messages, not the log, where the skill text itself also appears.

## Not measured

**Trigger accuracy in Codex.** Whether Codex picks each skill *implicitly* at the right moments is
unmeasured; every scenario invoked the skill explicitly (`$name`). The 100% trigger numbers in
[eval-results.md](../../eval-results.md) are Claude Code only.

**A putdown with something to reconcile.** In this run the test session's only leftover work was
the live thread (writing the seed tests), which correctly stays in the handoff, so putdown's
reconcile reported "unchanged". A scenario where the session finishes an open item (so reconcile
must *close* it) is the next check worth adding.
