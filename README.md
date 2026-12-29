# charles-agent-skills

Eight skills that I've built that are fundamental to my agentic workflow. Built for both **[Claude Code](https://claude.com/claude-code)** and **[OpenAI Codex](https://developers.openai.com/codex)**. Each skill ships in two versions, one per tool, built from a single source so they never drift apart.

![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)
![Trigger accuracy](https://img.shields.io/badge/trigger%20accuracy-100%25-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skills-purple)
![OpenAI Codex](https://img.shields.io/badge/OpenAI%20Codex-skills-black)

Five of them make up the **Session Continuity Loop**, which carries an agent's memory from one session to the next. The other three are **stand-alone skills** that you can install on their own.

Every skill is tested in both tools. In Claude Code, each one scores **100% trigger accuracy** on a 20-query benchmark: it fires when it should and stays quiet when it shouldn't. In Codex, every skill runs end to end through the real Codex CLI, and all **46 of 46** checks pass. The details are in [How they're tested](#how-theyre-tested).

## The Session Continuity Loop

![The Session Continuity Loop: pickup, openthreads, takenotes and putdown in a loop, with lookback in the middle](assets/session-continuity-loop.svg)

Without this five-skill set, an agent's working memory resets with every fresh session. These five fill the memory gap between sessions and keep that memory healthy and complete, preventing duplicated mistakes and stale knowledge. Start every session with a pickup. Use openthreads, lookback and takenotes while you work, as you see fit, then end the session with a putdown, and never repeat yourself again.

The names below are how you run them in Claude Code. In Codex, type `$pickup` instead of `/pickup`, and so on.

### 1. `/pickup`

Starts a fresh session by finding the latest handoff and the open threads, briefing you on both, and waiting for your go-ahead before doing anything.

**When to use it:** First thing in a new session, before any other work, so you start with the backlog and last session's state in view.

**Why I built it:** The other half of Putdown. A note nobody reads is useless; this makes reading it automatic. A handoff written in Claude Code can even be picked up in Codex, and vice versa.

### 2. `/openthreads`

Keeps the project's living to-do list in one file: parked ideas, decisions waiting on you, work nobody has picked up yet. Each task gets a short ID you can refer to ("do T-7") and says whose turn it is, and finished tasks become a 60-day log of outcomes.

**When to use it:** As you work, whenever something gets parked: an idea for later, a question for someone else, a task no session owns yet. Putdown sweeps up anything you forgot.

**Why I built it:** A handoff holds one session's next steps and memory holds facts. Neither held the backlog, so parked ideas lived in people's heads until someone re-read two weeks of notes.

### 3. `/lookback`

Finds what was asked, said or decided in an earlier session, in this project or any other, even months back. It reads the handoffs, notes and memory first, then searches past Claude Code and Codex conversations, and answers with quoted lines and where they came from.

**When to use it:** Any time during a session that you point back at earlier work in your own words. Like openthreads and takenotes, you can use it as often as you need between a pickup and a putdown.

**Why I built it:** The loop writes down what matters, but not everything. "Remember when I asked you to speed up the door alerts?" shouldn't depend on you recalling which project or which week.

**What it needs:** Python 3.9 or newer. In Claude Code, also raise `cleanupPeriodDays` in `~/.claude/settings.json`: the default of 30 days deletes old conversations, and lookback can't search what's gone. More in [its README](claude/session-continuity/lookback/README.md).

### 4. `/takenotes`

Saves what a session learned (decisions, dead ends, how the tools really behave) to permanent memory, then goes back over what's already stored and fixes anything that has become false.

**When to use it:** Any time you learn something that should outlive the session, not only at the end. A Putdown is a sticky note for tomorrow; a Takenote is a fact for forever.

**Why I built it:** Every assistant can save new facts; almost none check whether old ones are still true. Stale memory is worse than none: it argues the agent out of work that's already done.

### 5. `/putdown`

Ends a session with a handoff note: where things stand, what's half-done, what must not slip, what was tried and failed. Then it saves everything to GitHub.

**When to use it:** At the end of every working session, or when the context window is filling up. It runs Takenotes first and Openthreads last, so one command saves all three.

**Why I built it:** A fresh session wipes the agent's working memory. Without a handoff, every session starts from zero and repeats the same dead ends.

**Finding a session later:** Claude Code names a session after your first message, so all of mine that started with `/pickup` had pretty much the same name in the `/resume` list. Now Putdown and Pickup name the session after the work instead, for example "Checkout page tax rounding bug". If you've already named a session yourself, they'll leave it alone. (This one is for Claude Code only.)

### Why it's five skills and not one

Each one keeps a different kind of memory. A putdown is a note to your next session, and it goes stale once you act on it. A takenote is a fact you keep forever. An open thread is a task that outlives any one session, and the day it's done it becomes a one-line outcome that's kept for 60 days. Lookback reaches back into all of it, and into the old conversations themselves.

They read what each other write, so install all five together. The full guide is in [claude/session-continuity/README.md](claude/session-continuity/README.md).

## Stand-alone skills

Three skills that work on their own, with no set to join. Pick whichever you like; each one installs on its own.

### `/newproject`

One command builds a new project folder with everything it needs: agent instructions, a memory folder, git, an optional GitHub repo, and an entry in the workspace index.

**When to use it:** Whenever you start a project. It's safe to re-run on a folder you already have: it only adds what's missing and never overwrites anything.

**Why I built it:** Setting a project up by hand takes a dozen steps and it's easy to forget one.

More in [its README](claude/newproject/README.md).

### `/grill-me`

Turns the agent into a sharp, friendly interrogator for any plan, design, or idea: it asks the questions you're avoiding in short numbered rounds, each with a recommended answer, and keeps a written record of what was decided. Adapted from Matt Pocock's grill-me.

**When to use it:** Before you build. Bring a plan, a design, or a business idea you want stress-tested. Its one hard rule: it never does the task itself, only interrogates it.

**Why I built it:** It's the only skill here that pushes back. Everything else makes it easier to build; this one makes it harder to build the wrong thing.

More in [its README](claude/grill-me/README.md).

### `/skill-dict`

Keeps a tidy catalog of every skill and plugin you've installed, with one entry per skill and a one-table index. It can sync the catalog and check for updates.

**When to use it:** When you want to know what's installed or what a skill does, and after you add or update a plugin so the catalog stays current.

**Why I built it:** Asking an agent "what skills do I have?" normally dumps thousands of words into the conversation. The catalog answers in one small table, about 8× cheaper every time.

More in [its README](claude/skill-dict/README.md).

## The workspace these skills assume

Each skill works on a single project folder. Together, they work best on a **multi-project workspace**: one root folder with a short umbrella `CLAUDE.md`, one subfolder per project, and a shared memory hub that a small script links into every project, so a preference you write once applies everywhere.

`/newproject` builds each project folder, and `/takenotes` decides whether a note belongs to the hub or to one project. `/pickup` and `/putdown` carry sessions across the gaps, `/openthreads` keeps each project's backlog where the next session will see it, and `/grill-me` makes you defend a plan before any of that starts.

The [`workspace/`](workspace/) folder has the whole setup: a copy-and-paste guide, the `fanout-memory.sh` helper that `/newproject` and `/takenotes` look for, an umbrella `CLAUDE.md` template, a test script that proves the helper works on your machine, and [`STACK.md`](workspace/STACK.md), the rest of my tool stack in install order.

To set someone else up, or to let Claude do it for you, point Claude at the guide and say "set me up like this":

```
https://raw.githubusercontent.com/cabaynes/charles-agent-skills/main/workspace/README.md
```

The guide opens with a section written for a Claude agent setting things up on a person's behalf.

## Install

Use the section for your tool. If you use both, install each version into its own tool. A handoff saved in a repo's `.putdowns/` folder can be picked up by either one.

### Claude Code

The loop, all five together:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/session-continuity/{pickup,openthreads,lookback,takenotes,putdown} ~/.claude/skills/ && rm -rf "$d"
```

The stand-alone skills, one line each:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/newproject ~/.claude/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/grill-me ~/.claude/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.claude/skills && cp -r "$d"/claude/skill-dict ~/.claude/skills/ && rm -rf "$d"
```

Or all eight at once:

```bash
git clone https://github.com/cabaynes/charles-agent-skills.git
mkdir -p ~/.claude/skills
cp -r charles-agent-skills/claude/session-continuity/{pickup,openthreads,lookback,takenotes,putdown} ~/.claude/skills/
cp -r charles-agent-skills/claude/{newproject,grill-me,skill-dict} ~/.claude/skills/
```

Then close your Claude Code window and open a fresh one so the new skills load. (Reload Window in VS Code doesn't start a fresh session; only a new window does.)

### OpenAI Codex

The loop, all five together:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/{pickup,openthreads,lookback,takenotes,putdown} ~/.agents/skills/ && rm -rf "$d"
```

The stand-alone skills, one line each:

```bash
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/newproject ~/.agents/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/grill-me ~/.agents/skills/ && rm -rf "$d"
d=$(mktemp -d) && git clone --depth 1 https://github.com/cabaynes/charles-agent-skills.git "$d" && mkdir -p ~/.agents/skills && cp -r "$d"/codex/skill-dict ~/.agents/skills/ && rm -rf "$d"
```

Or all eight at once:

```bash
git clone https://github.com/cabaynes/charles-agent-skills.git
mkdir -p ~/.agents/skills
cp -r charles-agent-skills/codex/{pickup,openthreads,lookback,takenotes,putdown,newproject,grill-me,skill-dict} ~/.agents/skills/
```

Then start a new chat (`/new` in the CLI, `Cmd+N` in the app) and run them as `$pickup`, `$putdown` and so on.

The workflow is the same in Codex; only the tool-specific parts change. `AGENTS.md` replaces `CLAUDE.md`, questions come as numbered lists in chat, and `/new` or a new chat replaces `/clear`. Codex has no memory a skill can write to, so `takenotes` saves Markdown notes that a short block in your global `AGENTS.md` loads each session. The Codex versions don't rename your chats. The full comparison is in [INSTALL.md](INSTALL.md#using-openai-codex-instead-or-as-well).

**If you're an agent installing these for someone:** find out which tool they use, copy that tool's folders into its skills folder as shown above, and tell them to start a fresh session. Don't mix them: the `claude/` versions call Claude-only tools, and the `codex/` versions call Codex's.

Symlinking instead of copying, updating, and troubleshooting are all covered in [INSTALL.md](INSTALL.md).

## How they're tested

### In Claude Code: trigger accuracy

Each skill was checked against an 18-rule rubric drawn from Anthropic's `writing-skills` and `skill-creator` guides, then run through skill-creator's description benchmark. That's 20 queries per skill: 10 that should trigger it, and 10 near misses that shouldn't. An AI judge scores each one against the skill's description, and the bar to pass is 80% on both recall and precision.

Every skill scored 10 out of 10 on both:

- `/pickup`: 2026-05-13
- `/openthreads`: 2026-10-12
- `/lookback`: 2026-12-01
- `/takenotes`: 2026-08-03
- `/putdown`: 2026-05-13
- `/newproject`: 2026-05-13, after a revision to its description
- `/grill-me`: 2026-09-08, after a revision to its description
- `/skill-dict`: 2026-05-13

Trigger accuracy shows that a skill fires at the right time. `/takenotes` was also tested on whether it does the right thing once it fires: agents ran it against a test memory that was deliberately seeded with false facts, over two rounds that found and fixed ten defects. It ran again on 2026-09-25 against a memory that claimed a fix nobody had ever run. The method, every query's verdict, and the reasons behind each revision are in [eval-results.md](eval-results.md).

### In Codex: end-to-end behavior

Before porting, Codex itself reviewed every skill without changing anything. Its findings shaped the Codex versions and caught five real bugs in the Claude versions, which were fixed in 0.8.2. Then each Codex version ran through the real Codex CLI in a throwaway environment:

- **49 of 49 end-to-end checks passed.** For example, `putdown` makes exactly one commit and pushes it, and `pickup` repeats the handoff's "Must address" items word for word before it waits. `takenotes` stores a cross-project preference that a later, separate session follows, and `openthreads` adds, lists and closes tasks without committing, and converts a file in its old layout in place.
- **72 of 72 checks against the Agent Skills specification** passed.
- **A behavior rubric** graded each skill's output against the skill's own rules.

Most Codex tests run a skill by name. `lookback` was also tested on whether Codex picks it up on its own: in all 5 prompts that never named it, the run log shows Codex opening its SKILL.md. Details are in [tests/codex/RESULTS.md](tests/codex/RESULTS.md).

## Contributing

Bug fixes and improvements are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers what's likely to be merged and what to run before you open a pull request. How the repo is laid out, how the Codex versions are built, and how a release goes out are all in [MAINTAINING.md](MAINTAINING.md).

## License

[MIT](LICENSE), copyright 2026 Charles Baynes. Each skill folder has its own copy of the license, so a folder you copy on its own still carries it.
