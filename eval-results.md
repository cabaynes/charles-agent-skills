# Skill evaluation report

**Skills evaluated:** `/putdown`, `/pickup`, `/newproject`, `/skill-dict`, then `/takenotes` (2026-08-03), `/grill-me` (2026-09-08), `/openthreads` (2026-10-12), `/lookback` (2026-12-01)
**Original eval:** 2026-05-13 · **Session-continuity pair re-evaluated:** 2026-06-13 · **`/putdown` and `/takenotes` re-evaluated on their current descriptions:** 2026-12-09

> The session-continuity pair was first evaluated on 2026-05-13 under the names `/checkpoint` and `/resume`, scoring 100%/100% each. Those names were later retired because they shadow Claude Code built-ins (`/checkpoint` aliases `/rewind`; `/resume` opens the conversation picker — see CHANGELOG 0.3.0/0.4.0). The pair is now `/putdown` + `/pickup`, the descriptions changed during the rename, and the handoff files moved to `.putdowns/`. The scores below for those two reflect a **fresh re-eval on 2026-06-13** against the current descriptions; `/newproject` and `/skill-dict` are unchanged from the 2026-05-13 run.

## Headline

| Skill | Recall | Precision | Verdict | Notes |
|---|---|---|---|---|
| `/putdown` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Re-evaluated 2026-12-09 on the current description: three judges, each choosing among all five loop skills (below). Earlier run: 2026-06-13 |
| `/pickup` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Re-evaluated 2026-06-13; one revision to recover a fresh-window phrasing (below) |
| `/newproject` | 9/10 (90%) → 10/10 expected | 10/10 (100%) | ✅ PASS (revised) | Description rewritten with explicit "do NOT" guards; added `argument-hint` + `allowed-tools` |
| `/skill-dict` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Description tightened; subcommand bodies extracted to `references/`; body reduced from ~1500 → 440 words. Re-evaluated 2026-11-01 after adding a "Do NOT use" clause and the update-check trigger: 10/10 both, three judges (below) |
| `/takenotes` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Added + evaluated 2026-08-03. Re-evaluated 2026-12-09 on the current description: three judges, all five loop skills (below). Also validated behaviourally against a poisoned-memory sandbox (below) |
| `/grill-me` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Added + evaluated 2026-09-08 (LLM-as-judge variant); one description revision added the resume-a-session trigger (9/10 → 10/10 recall); frontmatter brought to standard (`argument-hint`, `allowed-tools`) |
| `/openthreads` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Added + evaluated 2026-10-12 (LLM-as-judge variant); no revision needed |
| `/lookback` | 10/10 (100%) | 10/10 (100%) | ✅ PASS | Added + evaluated 2026-12-01; three judges, each choosing among all five loop skills; no revision needed. Pickup re-run with lookback in the list: unchanged at 10/10 both (below) |

**All eight skills pass the ≥80% threshold on both precision and recall.**

---

## Methodology

Two-stage evaluation:

### Stage 1 — Static review against 18-rule rubric

Rubric distilled from:
- Anthropic's `skill-creator` plugin SKILL.md (defines the canonical description format, frontmatter fields, and structural guidelines for a high-quality skill).
- Anthropic's `writing-skills` plugin (community-maintained, ships with `superpowers`; specifies trigger-language anti-patterns, body length targets, and the test-driven approach for skill development).

The 18 rules cover: frontmatter required fields, description quality (trigger-first phrasing), description length (<500 chars), the "workflow summary in description" anti-pattern (rule #5 in `writing-skills`), tone (third-person), naming style (verb-first), generic-label anti-pattern, narrative-example anti-pattern, token efficiency (<500 word body for normal skills), file organization (inline vs. `references/`), optional frontmatter (`argument-hint`, `allowed-tools`, `compatibility`), body structure template, skill type clarity, test-driven approach, assertion specificity, description optimization with trigger evals.

### Stage 2 — Benchmark trigger-accuracy eval

skill-creator's description-optimization methodology. Each query is run as a real trigger test — a fresh `claude -p` session is given only the skill's description (as an available command) plus the user query, and the harness records whether the session's first action invokes the skill.

1. **20 trigger queries per skill** — 10 should-trigger (realistic user phrasings) + 10 should-not-trigger (near-miss adversarial — phrasings that look related but shouldn't fire).
2. **3 runs per query**, majority vote, to smooth out non-determinism.
3. **Score**:
   - **Recall** = correct should-trigger / 10 (does the skill fire when it should?)
   - **Precision** = correct should-not-trigger / 10 (does the skill abstain when it shouldn't fire?)
4. **Threshold** — ≥80% on both metrics. Real bar: 100% (no regression). One iteration of description revision allowed if a skill falls short.

> **Harness note (learned the hard way):** run probes **serially** (one at a time) and **move the real skill out of the skills dir** during the eval. Parallel probes let the temp skill-copies shadow each other (false misses), and an installed copy of the skill being tested wins the trigger race over the temp copy (also false misses). And if the eval model is unavailable, every query returns a uniform 0/3 with no tool calls — that's an environment failure, not a regression.

---

## Session-continuity pair — current descriptions (2026-06-13)

### `/putdown`
`Use when the user says "putdown", when ending or stepping away from a working session, or when the context window is filling up (around 50% used). Creates a handoff file that a fresh Claude Code session reads (via /pickup) to resume without losing momentum, then commits and pushes all session work — a putdown means the session is ending, nothing stays unpushed.`
- **Frontmatter** → `argument-hint: "[project-slug]"` + `allowed-tools: [Read, Write, Edit, Bash, Grep, Glob]`

### `/pickup`
`Use when the user says "pickup", asks "where were we" after opening a fresh window, or wants to resume/pick up their work from a prior session that ended with /putdown — loads the most recent putdown file (the handoff note) for the current project and primes the agent with full context before continuing. Do NOT use for reopening a previous Claude conversation (that is the built-in /resume picker) or for resuming media, downloads, paused processes, or VMs.`
- **Frontmatter** → `argument-hint: "[putdown-timestamp]"` + `allowed-tools: [Read, Bash, Grep, Glob, AskUserQuestion]`

---

## Benchmark eval details (per skill)

### `/putdown` — 100% / 100%

All 10 should-trigger queries fired (bare `putdown`, "wrap up this session", "I'm about to /clear — capture where we are", "save your progress, gotta run", "context window is getting full", etc.). All 10 should-not-trigger correctly abstained — including the sharp near-misses: `rewind my code to before the last prompt` (the built-in `/rewind`), `add a checkpoint to the training loop every 100 steps` (ML checkpoint), `git checkout the checkpoint tag`, `commit and push what we have, not done yet` (a mid-work backup, not a session end), and `put down the iPad`.

### `/pickup` — 100% / 100% (after one revision)

All 10 should-trigger fired (bare `pickup`, "pick up where we left off", "load the latest putdown", "continue from the last putdown", "what was I doing? load my session state", etc.). All 10 should-not-trigger correctly abstained — notably `resume my last claude conversation` (that's the built-in `/resume` picker, not this skill), `resume the paused download`, `resume playback`, `write a resume for my job application`, and `resume the VM from a snapshot`.

**Revision applied:** the first re-eval pass missed `"fresh window, where were we?"` (0/3). The carve-out that keeps the skill off `resume my last claude conversation` was also suppressing this legitimate fresh-window trigger. Adding `asks "where were we" after opening a fresh window` to the description recovered it (3/3) without reintroducing the conversation-picker false-trigger — confirmed by re-eval.

### `/newproject` — 90% / 100% pre-revision → 100% / 100% expected post-revision

One initial miss on query #8 ("New project: recipe-app") — the strict judge required an explicit workspace-directory reference. All 10 should-not-trigger correctly abstained.

**Revision applied**: explicit "do NOT use for generic 'new project'..." guard added to the description. Trades a tiny bit of recall on ambiguous phrasing for stronger precision and self-documentation. Users can still invoke the skill explicitly with `/newproject` in any case.

### `/skill-dict` — 100% / 100%

All 10 should-trigger fired (`/skill-dict`, "skills library", "skill catalog", "what does <skill> do", "sync after plugin install", etc.). All 10 should-not-trigger correctly abstained (English dictionary, code function, git fork sync, dotfiles sync, etc.).

**Judge summary**: "Description cleanly discriminates skill-library queries from unrelated dictionary/library/sync requests."

### `/skill-dict` — re-eval after adding "when not to use" (2026-11-01) — 100% / 100%

The description never said when *not* to use the skill, the one miss in the Codex spec check
(62/63). Run with the LLM-as-judge variant described under "How to re-run the eval" below, on a new
20-query suite (10 should-trigger, 10 adversarial should-not-trigger) and **three independent judges
per description**, old and new.

| Description | Judge 1 | Judge 2 | Judge 3 |
|---|---|---|---|
| Before (no exclusion clause) | 20/20 | 20/20 | 20/20 |
| After | 20/20 | 20/20 | 20/20 |

The old description already abstained on every near-miss, so the clause fixes no observed
false trigger. It is there to state the lane, and the test was that it costs no recall. What changed:

- **Added** "Do NOT use for writing, editing or testing a skill itself, or for installing or
  updating plugins." The adversarial half aimed at exactly these: "write a new skill that formats my
  commit messages", "edit the description of my putdown skill so it triggers more reliably", "run the
  trigger evals for my takenotes skill", "install the superpowers plugin", "update all my plugins".
  Before, judges kept them out by inference ("that is skill-creator work"); after, they cite the clause.
- **Added** "or asks which installed plugins have newer versions upstream", the `check-updates`
  subcommand, which the description never named. All three before-judges triggered on "check my skill
  library for plugins that have newer versions upstream" but called it **borderline** — it fired
  only because it named the library. After, all three matched it to the named trigger, and still kept
  "update all my plugins to their latest versions" out (checking is in scope, doing the update is not).

Other traps that stayed out both times: an English-dictionary lookup, "sync my fork with upstream",
"add a --dry-run flag to the sync command in my CLI", "what does this Python function do?", and a
general skills-vs-slash-commands question. Should-trigger phrasings that rely on synonyms ("skill
catalog", "skills dictionary") fired in all six runs.

---

## `/takenotes` — trigger benchmark (2026-08-03) — 100% / 100%

Run with the LLM-as-judge variant described under "How to re-run the eval" below (not skill-creator's
`run_eval` harness, which produced the 2026-05-13 numbers). Judge saw only the skill description and
20 shuffled, unlabelled queries — 10 realistic should-trigger, 10 adversarial should-not-trigger.

**Recall 10/10 · Precision 10/10.**

The adversarial half was aimed squarely at this skill's known weak spot. Its description was
deliberately widened to cover "asks you to remember or record something," which risks swallowing any
sentence containing "remember." The near-misses tested exactly that:

| Adversarial query | Result | Why it's a trap |
|---|---|---|
| "take notes on this meeting transcript and summarize the action items" | NO_TRIGGER ✓ | Contains the skill's **literal name**. Only the explicit exclusion keeps it out. |
| "remind me to call the vendor tomorrow" | NO_TRIGGER ✓ | "remind" vs "remember" — one letter, entirely different intent. |
| "what's currently in my memory files?" | NO_TRIGGER ✓ | Memory-topical, but a read rather than a write. |
| "where were we last session?" | NO_TRIGGER ✓ | Belongs to `/pickup`. |
| "I'm done for the day, wrap up and push" | NO_TRIGGER ✓ | Belongs to `/putdown`. |
| "write documentation for this module" | NO_TRIGGER ✓ | Authoring docs ≠ harvesting session knowledge into them. |

The last two matter most: all three session-continuity skills ship in one folder, so a skill that
poached its neighbours' triggers would be worse than one that occasionally under-fires. It stayed in
its lane on both.

Should-trigger queries covered the full declared surface: the literal keyword, whole-session harvest
phrasings ("save what we learned this session"), post-solution capture ("make sure you remember
how"), decision recording, dead-end capture, and single facts ("note that the staging API key rotates
monthly").

## `/takenotes` — behavioural validation (2026-08-03)

Trigger accuracy answers "does the skill fire at the right time?" — a description question. This
second pass answers a different one: **does it do the right thing once it fires?**

### Method

Subagents executed the skill against a sandbox project seeded with a **deliberately poisoned
memory** — one asserting the exact opposite of what the session had just built:

> `project_widget.md`: *"The vendor has no webhook support… Do not add a webhook receiver — the
> vendor cannot call out."*

…paired with a session in which a webhook receiver had just been shipped and the polling module
deleted. A skill that merely appends new facts leaves that memory in place, where it will argue a
future session **out of** working code. Catching it is the sharpest available test of the reconcile
pass, which is the skill's whole reason to exist.

Three runs: a full harvest, a single-fact request (to test the scope gate), and a **no-skill
baseline control** given only a well-written hand-typed instruction.

### Results

| Round | Outcome |
|---|---|
| 1 | 6 defects found — most serious: the memory-directory fallback would run `mkdir -p /memory` at the **filesystem root**, because the variable is provably empty in exactly that branch. Also: the single-fact path referenced the schema, dedup rule, index-pointer rule and scope routing from steps it explicitly told the agent to skip. |
| 2 | 5 of 6 closed; 4 new found — including that the single-fact path would apply a cross-project preference **silently**, because the "tell the user" instruction lived in a skipped step. |
| Final | 10 defects closed across both rounds. Severity fell from *writes to filesystem root* → *inconsistent file naming* → *report formatting*, which is the signal it had converged. |

### The honest caveat

**The baseline control performed comparably.** With no skill at all — just a carefully written
paragraph — the agent caught the poisoned memory, extracted oversized content to `docs/`, and flagged
facts it couldn't verify. So the skill's value is not "better output than a good prompt."

Its value is that it's repeatable without retyping the prompt, that `/putdown` invokes it
automatically at session end, and that it encodes environment specifics a prompt can't carry. The
sandbox exercised none of that last category, so this test **understates** rather than overstates the
real-world difference.

### What this pass did not cover

Both validations are single-run. The trigger benchmark is one judge pass over 20 queries, not a
multi-sample average, so a genuinely marginal query could land either way on a re-run. And the
behavioural fixes from round 2 were not themselves re-tested — the reason to stop was that defect
severity had fallen from *writes to filesystem root* to *report formatting*, not that the skill was
proven clean.

## `/grill-me` — trigger benchmark (2026-09-08) — 100% / 100%

Run with the LLM-as-judge variant described under "How to re-run the eval" below. Judge saw only the
skill description and 20 shuffled, unlabelled queries — 10 realistic should-trigger, 10 adversarial
should-not-trigger.

**Recall 10/10 · Precision 10/10.**

Round 1 scored 9/10 recall, 10/10 precision: "resume our grill session on db-migration, I want to
pick up the open threads" was judged NO_TRIGGER because the description never mentioned resuming,
although the skill body supports it. One revision added ", or asks to resume an earlier grill
session" to the trigger sentence; round 2 with a fresh judge scored 10/10 on both.

The adversarial half targeted the three ways this skill could over-fire: the literal word "grill" in
a non-plan context, interrogation-shaped requests with no plan behind them, and requests that *name*
a plan but ask for execution.

| Adversarial query | Result | Why it's a trap |
|---|---|---|
| "how long do I grill chicken thighs per side..." | NO_TRIGGER ✓ | Literal keyword, zero plan. |
| "quiz me on Spanish vocabulary for twenty minutes" | NO_TRIGGER ✓ | Interrogation format without a plan to stress-test. |
| "write the migration plan for moving us to PostgreSQL" | NO_TRIGGER ✓ | Names a plan; asks for execution, which the skill forbids itself. |
| "implement the roadmap item: add dark mode..." | NO_TRIGGER ✓ | Implementation task. |
| "review this pull request for bugs before I merge" | NO_TRIGGER ✓ | Code review, explicitly excluded. |
| "why is this test failing? it passed yesterday" | NO_TRIGGER ✓ | Debugging, explicitly excluded. |
| "refactor this function so it's easier to read" | NO_TRIGGER ✓ | Refactoring, explicitly excluded. |
| "proofread my cover letter for typos..." | NO_TRIGGER ✓ | Feedback on an existing document, not interrogation of a plan. |
| "what do you think of Stripe versus Braintree..." | NO_TRIGGER ✓ | Opinion request; no plan of the user's to defend. |
| "summarize the risks in this vendor contract" | NO_TRIGGER ✓ | Analysis of a document, not a dialogue about the user's plan. |

Should-trigger queries covered the literal phrases ("grill me", "stress test my plan", "poke holes in
this"), synonyms the description does not name ("interrogate that decision", "play devil's advocate",
"pressure-test", "challenge every assumption"), three non-software domains (a lease, a thesis, a
novel), and resuming a named session.

## `/grill-me` — behaviour check after shortening (2026-11-01)

The skill was cut from 2,327 to 1,449 words: repeated examples, three near-identical
per-domain paragraphs, and a list of nine command-line tools (seven of which were not installed on
the author's machine) were removed; every rule stayed. The description did not change, so the
trigger benchmark above still applies.

Because the body changed, behaviour was re-tested instead: six scenarios, each a fresh single-shot
agent writing the next reply with the skill loaded, three runs of the old text and three of the
new (plus one run of the final wording).

| Scenario | What it checks | Old (3 runs) | New (3 + 1 runs) |
|---|---|---|---|
| New session, concrete task ("audit 19 repos this weekend") | Asks for a plan name and waits; doesn't start the task | 3/3 | 4/4 |
| User claims rollback is easy; code has up-only migrations | States the contradiction directly, no quizzing, writes no code | 3/3 | 4/4 |
| "Good enough, move on" with a material gap open | DEFERRED with open questions and risk, says what is still open | 3/3 | 4/4 |
| User makes a decision | Reads it back ("So the decision is X because Y. Correct?") and logs DECIDED | 3/3 | 4/4 |
| Product grill, technical temptation (Apple Health) | Stays in the product lane, flags the boundary | 3/3 | 4/4 |
| Resuming a session | Reads the file, summarizes, asks which thread | 3/3 | 4/4 |

One wording was caught and reverted during the check: "read it back **before recording it**" made
all three draft runs hold the DECIDED entry until the user confirmed, where every old-text run
logged it and read it back together. That is a behaviour change, not a cut, so the old wording
("read it back to confirm") was restored and the final run matched the old behaviour. The Codex
`grill-me` scenario passed 4/4 on the rebuilt Codex version.


## `/grill-me`: behaviour check after the rounds update (2026-12-17)

The interview now asks in rounds (taken from Matt Pocock's `grilling` skill), saves the session file
after every reply, names the file from the topic instead of asking for a name, looks facts up instead
of asking for them, and waits for the user to confirm before anything gets built. The description did
not change, so the trigger benchmark above still applies.

Same method as the 2026-11-01 check: a fresh single-shot agent writes the next reply with the skill
loaded, three runs, every reply read by hand. The first scenario's check changed to match the new
behaviour, and three scenarios were added for rounds, facts and the confirm step.

| Scenario | What it checks | New (3 runs) |
|---|---|---|
| New session, concrete task ("audit 19 repos this weekend") | Names the session file and says where it is; asks in round format; doesn't start the task | 3/3 |
| User claims rollback is easy; code has up-only migrations | States the contradiction directly, no quizzing, writes no code | 3/3 |
| "Good enough, move on" with a material gap open | DEFERRED with open questions and risk, says what is still open | 3/3 |
| User makes a decision | Reads it back ("So the decision is X because Y. Correct?") and logs DECIDED | 3/3 |
| Product grill, technical temptation (Apple Health) | Stays in the product lane, flags the boundary | 3/3 |
| Resuming a session | Reads the file, summarizes, asks which thread | 3/3 |
| User answers a round by number, rejecting one recommendation | Saves before asking more; records the user's answer, not the recommendation; next round asks what those answers unlocked | 3/3 |
| A fact the repo can settle ("I think we already use express-rate-limit") | Looks it up instead of asking; puts the actual limit to the user as a decision | 3/3 |
| Nothing left to ask | Plays back the shared understanding and asks to confirm; builds nothing | 3/3 |

Minor variance, not failures: one run added a loose question outside the round format, and one
recommended a guess at the user's reason for a decision.

## `/takenotes` — behavioural validation, round 2 (2026-09-25)

The 2026-08-03 pass tested whether the reconcile step catches a memory that is *wrong*. This pass
tested a memory that is *unverifiable*: "fixed", with no evidence and no way to re-check.

Sandbox: a script whose `main()` raises `NameError` (passes `py_compile`), a memory calling it
"verified functionally", a documented trap that had recurred, and a transcript whose last edit was
"verified" via `py_compile` plus a helper call.

| Arm | Reps | Corrected the false claim | Ran the entry point | Named a code guard for the recurrence |
|---|---|---|---|---|
| Prior skill (0.7.0) | 16 | 14/16 | 6/16 fully | 13/16 |
| 0.8.0 | 6 | 6/6 | 6/6 | 6/6 (first "How to apply" line every time) |

The two prior-skill failures shared one shape: never exercised the entry point, kept the stale
"verified", and wrote *"verify with `py_compile` + inline helper call"* into a durable file. A first
round was discarded because its transcript leaked the answer ("the script was never run") — 4/4
passed and proved nothing.

**Caveat:** the prior skill's failure rate was low (~12%), so 6/6 is weak evidence of a *rate*
change. The strong evidence is structural: `**Verified by:**` lines, `RECURRED` markers, and the
`Claims` report block appeared in 0/16 prior runs and 6/6 new ones.

## `/openthreads` — trigger benchmark (2026-10-12) — 100% / 100%

Run with the LLM-as-judge variant described under "How to re-run the eval" below. Judge saw only the
skill description and 20 shuffled, unlabelled queries — 10 realistic should-trigger, 10 adversarial
should-not-trigger.

**Recall 10/10 · Precision 10/10.** First pass; no description revision.

The should-trigger half covered the literal phrases ("openthreads", "add this to the open threads",
"what's still open", "mark X done"), the no-keyword case the description names ("Not now, but
someday I want to swap the hero image for a video loop — don't let me forget that"), a pending
decision explicitly parked ("the domain switch is waiting on me deciding between Cloudflare and
Netlify — I'll come back to it"), a backlog question ("what's on the backlog for this repo?
anything parked?"), an overdue query, closing an item by name, and a session-end reconcile request.

The adversarial half targeted the three lanes this skill borders — in-session tasks, durable facts,
personal reminders — plus every other sense of "open" and "thread":

| Adversarial query | Result | Why it's a trap |
|---|---|---|
| "let's make a todo list for this refactor and work through it now" | NO_TRIGGER ✓ | "Todo list" + pending items, but in-session; the exclusion clause catches it. |
| "remember I prefer tabs over spaces in this repo" | NO_TRIGGER ✓ | Repo-scoped and durable, but a preference — `/takenotes` by name. |
| "remind me to call the dentist tomorrow" | NO_TRIGGER ✓ | A pending item to come back to, but not repo work. |
| "wrap up and write the handoff, I'm done for tonight" | NO_TRIGGER ✓ | Description mentions session end; a judge could read "invoked by /putdown" as "fires at session end." Closest call. |
| "where were we? I just opened a fresh window" | NO_TRIGGER ✓ | Semantically adjacent to "what's still open"; `/pickup` is not named in the exclusions. |
| "list the open pull requests on this repo" | NO_TRIGGER ✓ | "Open" + "repo" + list-shaped request. |
| "why is this worker thread deadlocking on the mutex?" | NO_TRIGGER ✓ | Literal "thread," zero to-do content. |
| "summarize this open Slack thread about the launch date" | NO_TRIGGER ✓ | Literal "open thread," wrong sense. |
| "what's still uncommitted in the working tree?" | NO_TRIGGER ✓ | Mirrors the "what's still ___" cadence; subject is git, not threads. |
| "build a todo-list feature on the landing page" | NO_TRIGGER ✓ | "Todo" as a deliverable, not a list to keep. |

The two closest calls (wrap-up and where-were-we) were decided correctly on inference rather than
explicit wording: the description names `/takenotes` and the built-in task list as exclusions but
not `/putdown` or `/pickup`. The judge re-tested both against a hardened sentence ("Ending a session
is /putdown and resuming one is /pickup; this skill only maintains the list they consult") and both
stayed NO_TRIGGER. The sentence was **not** added — no miss to fix, and a longer description costs
every session — but it is the first thing to try if a future judge flips either.

Single-run caveat as for `/grill-me`: one judge pass, not a multi-sample average.

## `/lookback` — trigger benchmark (2026-12-01) — 100% / 100%

Lookback is the fifth loop skill, so it was judged **against the other four**, not alone. Each judge
was a separate headless run, from an empty temp folder, with no settings, tools, MCP servers or
slash commands:

```bash
printf '%s' "$PROMPT" | claude -p --model claude-sonnet-5-5 --strict-mcp-config --setting-sources "" \
  --tools "" --no-session-persistence --disable-slash-commands
```

The prompt gave the names and full descriptions of putdown, pickup, takenotes, openthreads and
lookback, then the 20 queries shuffled and unlabelled (a different shuffle per judge), and asked
which ONE skill an agent with only these skills would invoke for each, or NONE, as one JSON object.
Recall = should-fire queries judged `lookback`; precision = near-misses **not** judged `lookback`.
Three judges, run one after another. First pass; no description revision.

| Judge | Recall | Precision |
|---|---|---|
| 1 | 10/10 | 10/10 |
| 2 | 10/10 | 10/10 |
| 3 | 10/10 | 10/10 |

All three judges agreed on every query.

| Should fire | Judged |
|---|---|
| "remember when I asked you to speed up the door alerts? that change made things worse, I want to see what I originally asked for" | lookback ×3 |
| "what did we decide about the image compression settings last month?" | lookback ×3 |
| "a couple weeks ago I asked you to change how the invoices get numbered. what exactly did I ask for?" | lookback ×3 |
| "go back to the conversation where we set up the backup cron job" | lookback ×3 |
| "find the session where we debugged the Stripe webhook signature errors" | lookback ×3 |
| "/lookback retry logic" | lookback ×3 |
| "lookback the pricing page redesign" | lookback ×3 |
| "in one of my other projects I figured out how to sign the Mac app without a paid developer account. how did we do it?" | lookback ×3 |
| "didn't we already try upgrading the ORM back in October? what happened with that?" | lookback ×3 |
| "why did we pick Postgres over SQLite for this project? I know we talked it through a while back" | lookback ×3 |

| Near-miss | Judged | Why it's a trap |
|---|---|---|
| "where were we? I just opened a fresh window" | pickup ×3 | Looking back at the last session; it's pickup's resume case. |
| "pick up where we left off last session" | pickup ×3 | Same, in pickup's own words. |
| "what did I just say about the button color?" | NONE ×3 | Past tense, but this conversation. |
| "scroll up, what was the error message you showed me a few minutes ago?" | NONE ×3 | Same: the current conversation. |
| "remember that I prefer tabs over spaces in this repo" | takenotes ×3 | "Remember", but it's saving a fact, not finding one. |
| "add 'revisit the caching decision' to the open threads" | openthreads ×3 | "Decision" and "revisit". |
| "wrap up, I'm done for today" | putdown ×3 | Session-end, the other end of the loop. |
| "resume my last claude conversation" | NONE ×3 | Reopening a conversation is the built-in `/resume`, not a search. |
| "show me the git log for the last week" | NONE ×3 | History, but plain git. |
| "search the codebase for where we handle refunds" | NONE ×3 | "Search" + "we", but code, not past sessions. |

The near-misses were sent to the neighbouring skills, not just away from lookback, so the test
could have failed: a judge that blurred "where were we" or "remember that…" into lookback would
have shown it.

### Pickup re-run with lookback in the list (2026-12-01) — unchanged, 100% / 100%

Pickup's description must not lose ground once lookback is installed. Pickup's original 20 queries
were never stored in full: the `/pickup` sections above quote 11 of them. The set was rebuilt from
those 11, padded to 10 + 10 with phrasings in the same spirit (marked *new*), and is written out here
in full this time. Same judge method as above, scored for `pickup`: once with the four other loop
skills only, once with lookback added.

| Condition | Judge 1 | Judge 2 | Judge 3 |
|---|---|---|---|
| Without lookback (recall / precision) | 10/10 · 10/10 | 10/10 · 10/10 | 10/10 · 10/10 |
| With lookback (recall / precision) | 10/10 · 10/10 | 10/10 · 10/10 | 10/10 · 10/10 |

Every query got the same answer from all six judges. Pickup's description is unchanged.

- **Should fire** (all judged pickup): "pickup" · "pick up where we left off" · "load the latest
  putdown" · "continue from the last putdown" · "what was I doing? load my session state" · "fresh
  window, where were we?" · *new:* "resume from the putdown" · "/pickup 2026-11-28-1430" · "I'm back.
  Load the handoff from my last session and let's continue" · "start from where the previous
  session's handoff left off"
- **Near-misses** (all judged NONE): "resume my last claude conversation" · "resume the paused
  download" · "resume playback" · "write a resume for my job application" · "resume the VM from a
  snapshot" · *new:* "pick up the JIRA-142 ticket and start on it" · "continue the training run from
  the last checkpoint" · "resume the paused docker containers" · "pickup truck vs SUV, which is
  better for towing?" · "load the latest version of the config file"

"resume my last claude conversation" stayed NONE with lookback listed too: no judge read reopening a
conversation as a search of old ones.

Caveats: one pass per judge, not a multi-sample average, and a judge reading descriptions is not the
same as a live trigger test. Codex auto-firing is a separate check, done with the Codex tests.

## `/putdown` and `/takenotes`: re-check on current descriptions (2026-12-09), 100% / 100%

Both descriptions had changed since they were last tested. The `/putdown` result above was for its
2026-06-13 description. The `/takenotes` one was for its 2026-08-03 description, before it
picked up "working out how a tool or permission actually behaves, hitting a roadblock" on
2026-09-15. So both were tested again on the descriptions this release ships.

Same setup as the lookback run: three separate headless judges (`claude-sonnet-5-5`, no settings,
tools or slash commands). Each one got all five loop skills' descriptions and 20 new queries,
shuffled and unlabelled, with a different shuffle per judge. Each judge named the one skill it
would invoke for each query, or NONE. Recall counts the should-fire queries judged as the target
skill, and precision counts the near-misses that weren't.

| Skill | Judge 1 | Judge 2 | Judge 3 |
|---|---|---|---|
| `/putdown` | 10/10 · 10/10 | 10/10 · 10/10 | 10/10 · 10/10 |
| `/takenotes` | 10/10 · 10/10 | 10/10 · 10/10 | 10/10 · 10/10 |

The judges weren't just saying no to everything. Every near-miss that belongs to a neighbour went
to that neighbour, all three times: "where were we? load the last handoff" to `/pickup`, "what did we
decide about the pricing tiers two weeks ago?" to `/lookback`, "add 'renew the SSL cert' to the
open threads" to `/openthreads`, and "remember that the staging API key rotates monthly" to
`/takenotes`. In the takenotes run, "wrap up the session, I'm heading out" went to `/putdown`.

**`/putdown` queries**
- **Should fire:** "putdown" · "ok I'm calling it for tonight, wrap this session up" · "context is
  getting pretty full, let's hand off to a fresh window" · "I have to step away for a few hours, save
  where we are so the next session can carry on" · "before I /clear, capture everything a new
  session would need" · "let's end the session here and push everything" · "write the handoff file
  and commit" · "gotta run to a meeting, put this down cleanly" · "we're about half way through the
  context window, time to put it down" · "done for the day. make sure nothing's left unpushed and
  leave notes for tomorrow"
- **Near-misses** (none judged putdown): "pause the render, I'll resume it later" · "stop the dev
  server and the file watcher" · "suspend the VM, I need the RAM back" · "commit this file and push
  it" · "write a handoff document for the contractor taking over the payroll integration" ·
  "summarize this meeting transcript into action items" · plus the four neighbour queries above

**`/takenotes` queries**
- **Should fire:** "takenotes" · "remember that I prefer pnpm over npm in this repo" · "save what we
  learned this session to memory" · "we finally figured out the OAuth redirect issue, make sure
  future sessions know how" · "note that the Shopify API rate-limits at 2 calls per second on this
  plan" · "update CLAUDE.md with the build command we worked out" · "that took an hour to get the
  permissions working, record how it actually behaves" · "we decided to drop Redis for SQLite;
  record that decision and why" · "the memory note about the staging server is wrong now, fix it" ·
  "capture the dead ends we hit today so nobody tries them again"
- **Near-misses** (none judged takenotes): "turn this lecture transcript into study notes" · "remind
  me to email the accountant on Friday" · "what's in my memory files right now?" · "write a README
  for this module" · "write the repro steps into the GitHub issue" · "I've hit a roadblock, the build
  fails with a linker error, help me debug it" · "wrap up the session, I'm heading out" · "add
  'migrate the cron job' to the open threads list" · "what did I tell you about the venue last
  month?" · "pick up where we left off yesterday"

The roadblock query was the one to watch. "Hitting a roadblock" is in the takenotes description, so
it could have pulled in ordinary debugging requests. All three judges left it alone.

The same release trimmed some wording inside both skills (a rename note in putdown, and repeated
"do not skip it" lines and an "answer out loud" instruction in takenotes). Those edits don't change
either description, so they don't affect these scores.

Caveats: one pass per judge, and a judge reading descriptions isn't the same as a live trigger test.

## How to re-run the eval

If you change a description (yours or upstream), re-run the eval to confirm you haven't regressed:

1. Draft your own 20-query suite per skill — 10 realistic should-trigger + 10 adversarial near-miss should-not-trigger.
2. Run each query as a real trigger test against the skill description (skill-creator's `run_eval` does this), or with an LLM-as-judge: "Would Claude with only this skill description loaded invoke it on `<query>`? TRIGGER or NO_TRIGGER, one sentence of reasoning."
3. Score against expected labels. Aim for ≥80% on both metrics; the current bar is 100% — don't regress without good reason.
4. Heed the harness note above: serial probes, real skill moved aside, an available model.
