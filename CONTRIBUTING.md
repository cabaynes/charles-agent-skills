# Contributing

Pull requests are welcome. I built these skills for my own workflow, so the changes most likely to be merged are the ones that make them better without breaking that workflow.

## What's likely to be merged

- Bug fixes, like broken paths, edge-case crashes and typos.
- A skill description that triggers more accurately, with eval results to show it (see below).
- Shorter skill text that says the same thing just as clearly.
- New troubleshooting entries in [INSTALL.md](INSTALL.md).
- Fixes for Linux and WSL. For example, `sed -i ''` only works on macOS.
- Portability fixes to `workspace/fanout-memory.sh`. Keep `workspace/test-fanout.sh` passing, and add a scenario if you fix a bug it didn't catch.
- Corrections to `workspace/STACK.md` when a Claude Code release changes an install command.

## What's unlikely to be merged

- New skills. The repo is curated, so your own fork is the better home for those.
- Big changes to how the Session Continuity Loop works. Its five skills read what each other write and were tested together, so a change like that needs eval evidence.
- Removing the `~/CLAUDE/` references from comments where they explain the setup the skills came from.

## Before you open a pull request

1. **Edit the Claude version.** Every skill's source is in `claude/`. The `codex/` folder is generated from it, so never edit `codex/` by hand. After a change, rebuild it and run the spec check:
   ```bash
   python3 scripts/build-codex.py
   python3 tests/codex/spec_check.py
   ```
   If the build fails, a Codex overlay in `codex-overlays/` still points at the text you changed. [MAINTAINING.md](MAINTAINING.md#codex-versions) explains how to update it.

2. **Run the trigger eval if you changed a skill's description.** The method is in [eval-results.md](eval-results.md): write 20 queries for the skill (10 that should trigger it and 10 near misses that shouldn't), have an AI judge score each one against your new description, and put the precision and recall in your pull request. The bar to merge is 80% on both. Every skill scores 100% today, so please don't lower that without a good reason.

3. **Run the tests for what you touched.**
   - `lookback`: `cd claude/session-continuity/lookback/scripts && python3 -m unittest test_sessions`
   - `workspace/`: `bash workspace/test-fanout.sh`
   - The install commands: `bash tests/install-oneliners.sh` (needs a network connection)
   - Codex end to end: `python3 tests/codex/run_tests.py <skill>` runs real Codex sessions on your own Codex plan, so it's optional. I'll run the full suite before a release.

4. **Check that no personal paths slipped in.** This should only show the made-up example paths, `/Users/alice` and `/Users/a`:
   ```bash
   grep -rnI '/Users/' claude/ codex/ workspace/
   ```

5. **Keep it to one change per commit.** Squashing is fine; mixing unrelated changes in one commit isn't.

## Reporting a bug

Open an issue that includes:

- Which skill (`pickup`, `openthreads`, `lookback`, `takenotes`, `putdown`, `newproject`, `grill-me` or `skill-dict`), or `workspace/fanout-memory.sh`.
- Which tool and version: `claude --version` for Claude Code, or `codex --version` for Codex.
- Your operating system: macOS, Linux or WSL.
- A small example that shows the problem: exactly what you typed, what you expected, and what happened.

## Where the rules come from

The skills were written against two guides: Anthropic's `skill-creator` plugin and the `writing-skills` skill in the `superpowers` plugin. Their rules on trigger descriptions and frontmatter drive most of the design choices you'll see here.
