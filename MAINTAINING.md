# Maintaining `charles-agent-skills`

The release workflow. If you edited a local skill and want the change to show up in the public repo, this is the path.

## Mental model

- **Canonical source** = `~/.claude/skills/<name>/SKILL.md` (the local copies Claude Code uses day-to-day for the maintainer).
- **Public repo** = this folder (`~/CLAUDE/charles-agent-skills/`). A **one-way snapshot** of the canonical source, with personal paths and names sanitized.
- **Source of truth flows one direction**: local → repo. Never the other way.
- **`/newproject` is the exception** — it diverges intentionally. Local is hard-coded to `~/CLAUDE/`; the public copy uses `$WORKSPACE_DIR`. `snapshot.sh` skips it.

## How the repo is laid out

```
claude/            Claude Code versions, and the single source for everything
codex/             Codex versions, GENERATED from claude/, never edited by hand
codex-overlays/    only what differs for Codex, one file per skill
scripts/           snapshot.sh (refresh claude/), build-codex.py (build codex/)
tests/             install one-liner test; tests/codex/ has the end-to-end Codex tests and spec check
workspace/         the multi-project workspace pattern these skills assume
assets/            images used by the README (the loop diagram is a hand-written SVG)
```

## Files in this repo, and where each lives canonically

| Repo path | Canonical source | Refreshed by |
|---|---|---|
| `claude/session-continuity/putdown/SKILL.md` | **canonical here** (hand-maintained fork: degrades gracefully without /takenotes) | Edit directly |
| `claude/session-continuity/takenotes/SKILL.md` | **canonical here** (hand-maintained fork: detects the shared-memory symlink pattern instead of requiring it) | Edit directly |
| `claude/session-continuity/openthreads/SKILL.md` | **canonical here** (hand-maintained fork: the local version adds a planner add-on (`planner.md`) that mirrors a personal task manager, and names private projects; the public one is the same file format without the add-on) | Edit directly; `snapshot.sh` still sanitizes + residue-checks it |
| `claude/session-continuity/lookback/SKILL.md` (+ `README.md`, `scripts/`) | **canonical here** (the local install at `~/.claude/skills/lookback` is a copy of this folder, minus `test_sessions.py`). `scripts/` is carried byte-for-byte into `codex/lookback/` by `build-codex.py`; `scripts/test_sessions.py` is the unit suite: `cd claude/session-continuity/lookback/scripts && python3 -m unittest test_sessions` | Edit directly |
| `claude/session-continuity/pickup/SKILL.md` | **canonical here** since 2026-12-18 (hand-maintained fork: the local version calls the maintainer's own workspace scripts and the planner add-on; the public one uses plain checks) | Edit directly; `snapshot.sh` still sanitizes + residue-checks it |
| `claude/session-continuity/putdown/scripts/name_session.py` (+ `test_name_session.py`) | **canonical here** (the local install is a copy, minus the test). Claude Code only: `build-codex.py` skips it. Tests: `cd claude/session-continuity/putdown/scripts && python3 -m unittest test_name_session` | Edit directly |
| `claude/skill-dict/SKILL.md` | `~/.claude/skills/skill-dict/SKILL.md` | `snapshot.sh` |
| `claude/skill-dict/references/*.md` | `~/.claude/skills/skill-dict/references/*.md` | `snapshot.sh` |
| `claude/newproject/SKILL.md` | **this file is canonical here** (parameterized fork) | Edit directly |
| `skills/*/README.md` | **canonical here** | Edit directly |
| `skills/*/LICENSE` | Copy of root `LICENSE` | Manual copy or `cp` after editing root |
| `README.md`, `INSTALL.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `eval-results.md` | **canonical here** | Edit directly |
| `scripts/snapshot.sh` | **canonical here** | Edit directly |
| `claude/grill-me/SKILL.md` | `~/.claude/skills/grill-me/SKILL.md` (a symlink to `~/CLAUDE/skills-library/grill-me/SKILL.md`, which is the file to edit) | `snapshot.sh` |
| `workspace/fanout-memory.sh` | **canonical here** (parameterized fork of the maintainer's local `$WORKSPACE_DIR/scripts/fanout-memory.sh`, which hard-codes one hub path) | Edit directly; run `bash workspace/test-fanout.sh` |
| `workspace/test-fanout.sh`, `workspace/CLAUDE.md.template`, `workspace/README.md`, `workspace/STACK.md` | **canonical here** | Edit directly; re-verify `STACK.md` install commands against `claude --help` when Claude Code updates |

## Releasing an edit to an existing skill

You changed a local skill in `~/.claude/skills/`. To ship that change:

```bash
# 0. See every local change that isn't published yet (copies nothing; exits 1 if there are any)
bash ~/CLAUDE/charles-agent-skills/scripts/snapshot.sh --check
#    Auto-copied skills (grill-me, skill-dict) are published by step 1.
#    Hand-maintained forks (pickup, putdown, takenotes, openthreads, newproject) list the local
#    changes made since their last port: port the generic part into claude/ by hand, then save
#    the new baseline with `snapshot.sh --mark <skill>`. A change that only fits your own setup
#    still gets marked, so the next check starts clean. Run this before every release.

# 1. Refresh the repo snapshot (copy + sanitize the auto-copied skills)
bash ~/CLAUDE/charles-agent-skills/scripts/snapshot.sh

# 2. Review the diff
cd ~/CLAUDE/charles-agent-skills && git diff
#    The snapshot copies the WHOLE local file. If the diff shows local changes you aren't
#    releasing yet (or undoes a public-only wording), restore the file with
#    `git checkout -- <file>` and paste in only your hunk (done this way for 0.11.13).

# 2b. Rebuild + test the Codex versions (see "Codex versions" below)
python3 scripts/build-codex.py && python3 tests/codex/run_tests.py

# 3. If you changed a description: re-run the eval (see CONTRIBUTING.md)
#    Paste the new precision/recall + judge summary into eval-results.md
#    Update the headline table in eval-results.md if numbers changed

# 4. Bump CHANGELOG.md — add a new version entry under a new ## heading
#    Example:
#    ## [0.2.0] — YYYY-MM-DD
#    ### Changed
#    - /putdown: <one-line summary of the change and why>

# 5. Update the version badge in README.md if you bumped a major number

# 6. Verify sanitization (defense in depth — snapshot.sh hard-fails on residue:
#    a leaked "Charles" or a third-person pronoun (he/his/him/he's) left after
#    sanitizing aborts the snapshot. If it does, fix the LOCAL source — rewrite
#    third-person subject lines ("Charles maintains ... he's installed") as
#    possessives ("Charles's") or second person ("You maintain") — then re-run.)
grep -rnE '/Users/charles|Charles' ~/CLAUDE/charles-agent-skills/claude/

# 7. Commit + push
cd ~/CLAUDE/charles-agent-skills
git add .
git commit -m "<version>: <one-line summary>"
git push
```

That's it. The repo now reflects your local change.

## Codex versions

`codex/` is **generated**. Never edit it by hand. Each Claude skill in `claude/` is the single
source; `codex-overlays/<name>.overlay` holds only what differs for Codex (frontmatter, swapped
sections, exact text replacements). The directive format is documented at the top of
`scripts/build-codex.py`.

After any change to a skill (snapshot or hand edit), rebuild and test before committing:

```bash
cd ~/CLAUDE/charles-agent-skills
python3 scripts/build-codex.py          # rebuilds codex/ from claude/ + overlays
python3 tests/codex/spec_check.py       # instant; Agent Skills spec + repo conventions
python3 tests/codex/run_tests.py        # ~12 min; runs every skill through real `codex exec`
```

If your ChatGPT plan's Codex limit is used up, `--api-key-from path/to/.env` signs the throwaway
test home in with that file's `OPENAI_API_KEY` instead (billed per token). The key goes to
`codex login` on stdin, is stored only in the throwaway home's `auth.json` (file storage is forced,
never the keychain), and that file is deleted at the end of every run, even with `--keep`.
Record notable runs in `tests/codex/RESULTS.md`.

- **The build fails, and writes nothing, when an overlay's anchor text is gone.** That means a
  Claude edit touched a passage the Codex version replaces. Update the overlay to match, and check
  whether the Codex wording needs the same change.
- **The build also fails on leftover Claude-only terms** in the output (`AskUserQuestion`,
  `~/.claude`, `CLAUDE.md`, `/clear`, …). Add an `@@ allow <regex>` only for a deliberate mention.
- **The tests never touch your real `~/.codex`.** Each run uses a throwaway Codex home with a
  symlink to your sign-in, and pushes to a local bare repo. `--keep` keeps the logs.
- **Git commits in tests need `--approve-for-me`.** Codex's sandbox write-protects `.git`; the
  harness routes that approval through Codex's automatic review, standing in for a user approving
  the commit.

## Releasing an edit to `/newproject` (the public version)

`snapshot.sh` skips `/newproject` because local and public diverge structurally. If you want to update the public parameterized version:

```bash
# Edit directly in the repo:
vim ~/CLAUDE/charles-agent-skills/claude/newproject/SKILL.md

# Then steps 3–7 above (eval if description changed, bump CHANGELOG, verify, commit, push)
```

If you want to update the **local** (Charles-specific) version, edit `~/.claude/skills/newproject/SKILL.md` directly. That change does NOT propagate to the public repo unless you also make the equivalent change in the parameterized fork.

## Adding a new skill to the public repo

You authored a new skill at `~/.claude/skills/<new-name>/SKILL.md` and want it shipped.

1. **Decide bundling**: standalone (like `/skill-dict`) or part of a set (like the five skills of the Session Continuity Loop)? If part of a set, the skills live in a shared parent folder under `claude/`, and every install command that names the set has to name the new member too (README, INSTALL, the bundle README, `workspace/README.md`, and the Codex install line).
2. **Edit `scripts/snapshot.sh`**:
   - Add the new skill to the copy block at the top.
   - Add its `SKILL.md` (and any `references/*.md`) to the `SANITIZE_TARGETS` array.
3. **Run snapshot.sh**: produces `claude/<new-name>/SKILL.md` in the repo.
4. **Write `claude/<new-name>/README.md`**: ~400-500 words, sections: What / Benefits / Best practices / Why better than alternatives / Eval result / Install. Use `claude/skill-dict/README.md` as a template.
5. **Copy LICENSE**: `cp LICENSE claude/<new-name>/LICENSE`
6. **Update top-level `README.md`**: add a row to the "Standalone utilities" table (or create a new bundle section if it's a pair).
7. **Update `INSTALL.md`**: add a copy-command block for the new skill.
8. **Update `CHANGELOG.md`**: new version entry under a new `##` heading.
9. **Run the 20-query eval** on the new skill's description. Methodology in `CONTRIBUTING.md`. Append results to `eval-results.md` (headline table + per-skill section).
10. **Verify sanitization**: `grep -rnE '/Users/charles|Charles' claude/`
11. **Commit + push**.

## Verifying the release

Before pushing, sanity-check:

```bash
# Sanitization sweep (zero matches outside LICENSE copyright lines and snapshot.sh self-references)
grep -rnE '/Users/charles|Charles' ~/CLAUDE/charles-agent-skills/

# Confirm claude/ has no personal paths or names
grep -rnE '/Users/charles|Charles' ~/CLAUDE/charles-agent-skills/claude/

# Workspace folder: sanitization plus the helper's own test
grep -rnE '/Users/charles|Charles|job' ~/CLAUDE/charles-agent-skills/workspace/
bash ~/CLAUDE/charles-agent-skills/workspace/test-fanout.sh

# Diff against last release
cd ~/CLAUDE/charles-agent-skills && git diff HEAD~1
```

After pushing, open the GitHub repo and confirm:
- The new README content renders correctly, including the animated loop diagram and on a phone
- The badge images load
- The eval-results.md table reflects the latest numbers
- The skill folder structure looks right in the file browser

## What the eval is for

Each public skill should have ≥80% precision and recall on a 20-query trigger-accuracy benchmark before release. The bar today is 100% — don't regress it without good reason.

Methodology lives in `CONTRIBUTING.md`. Short version:

1. Draft 20 queries per skill — 10 should-trigger (realistic) + 10 should-not-trigger (adversarial near-miss).
2. Have an LLM-as-judge sub-agent score each query against just the skill description, deciding TRIGGER or NO_TRIGGER.
3. Compute recall = correct TRIGGER / 10, precision = correct NO_TRIGGER / 10.
4. If either drops below 80%, revise the description and re-run (max 2 iterations).

You can spawn 4 parallel sub-agents (one per skill, one query batch each) to make this fast. Past evals are in `eval-results.md` — replicate that structure for new entries.

## Why this workflow exists

- **Snapshot pattern** = local-as-source, repo-as-snapshot. Lets you edit one place (your daily-use copies) and ship without manual copy-pasting. Sanitization runs as part of the snapshot so you can't accidentally publish `/Users/charles/...` paths.
- **`/newproject` divergence** = the local version assumes Charles's `~/CLAUDE/` workspace + fan-out memory script; the public version reads `$WORKSPACE_DIR` and works without the helper. Maintaining both isn't free, but the alternatives are worse: either ship a Charles-specific skill nobody else can use, or make Charles's local workflow more complex.
- **`workspace/fanout-memory.sh` divergence** = same reason as `/newproject`. The local helper hard-codes the maintainer's hub path; the public one derives the hub from `$WORKSPACE_DIR`. Behavior is otherwise identical, and `workspace/test-fanout.sh` pins that behavior (seed, fan-out, idempotent re-run, non-universal files left alone, tilde expansion). Any change to the local helper's behavior gets mirrored here by hand, then the test is re-run.
- **Bundling `/pickup` + `/openthreads` + `/lookback` + `/takenotes` + `/putdown` (the Session Continuity Loop) in `session-continuity/`** = they only work as a set: `/pickup` reads what `/putdown` writes, `/putdown` runs the other two, and `/openthreads` only earns its keep when `/putdown` reconciles its file and `/pickup` reads it. Structural enforcement prevents anyone (including future-you) from installing part of the feature.
- **Eval gate on description changes** = trigger accuracy is the one quality metric that's easy to regress and hard to notice. Running the eval before pushing catches that automatically.

## Quick reference: the most common commands

```bash
# Most common: I changed a local skill and want to push the update
bash ~/CLAUDE/charles-agent-skills/scripts/snapshot.sh \
  && cd ~/CLAUDE/charles-agent-skills \
  && git diff  # review
# ...bump CHANGELOG, then:
git add . && git commit -m "..." && git push

# Less common: I changed only the parameterized /newproject in the repo
cd ~/CLAUDE/charles-agent-skills && git diff
git add . && git commit -m "..." && git push

# Verify nothing personal leaked
grep -rnE '/Users/charles|Charles' ~/CLAUDE/charles-agent-skills/claude/

# Re-snapshot from scratch (if local skills changed substantially)
bash ~/CLAUDE/charles-agent-skills/scripts/snapshot.sh
```
