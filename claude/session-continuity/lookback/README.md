# `/lookback`: find what was said or decided in an earlier session

Lookback is the fifth skill in the Session Continuity Loop. It lets you point back at earlier work in plain words, like "remember when I asked you to speed up the door alerts?", and the agent finds it. That works even months later, and you don't need to remember which session or project it was in.

It reads what the loop already wrote down first. Your handoffs and notes record what was decided and why, so most questions end there. Only when they aren't enough does it search the old conversations themselves. It answers with the quoted lines and where they came from: a file path, or the date, project and session id.

It works in Claude Code and in Codex, and it searches both tools' history from either one.

## Make it useful: one setting

**Claude Code deletes your conversations after 30 days by default.** Lookback can't search what's gone. To keep them, add this line to `~/.claude/settings.json`:

```json
"cleanupPeriodDays": 36500
```

That's about 100 years, so in practice it keeps everything. A few things to know:

- The setting is called `cleanupPeriodDays`. The default is 30 and the smallest allowed value is 1.
- `0` doesn't mean "keep forever". Claude Code rejects it as invalid.
- It only protects conversations from now on. Ones already deleted can't come back.
- If your organization manages your Claude Code settings, its value wins over yours.

When a search comes up short and your oldest Claude conversation is about 30 days old, lookback tells you this is why.

**Codex: nothing to change.** Codex doesn't document any age-based deletion of saved sessions. Archived sessions are still searched. Just know that `codex delete` removes a session for good.

## When it runs

It fires on its own when you talk about the past in your own words. For example:

- "remember when we changed the retry logic?"
- "what did we decide about the pricing page?"
- "a couple weeks ago I asked you to speed up the door alerts"
- "find the session where we set up the backups"

Type it when it doesn't fire, when you want history searched on purpose, or when your wording doesn't sound like looking back ("pull up the retry settings thread"):

- Claude Code: `/lookback <topic>`
- Codex: `$lookback <topic>`

It doesn't fire for something you said earlier in the same conversation. It also doesn't load your latest handoff to carry on working. That's `/pickup`.

If you'd rather it only ran when you type it:

- **Claude Code:** add `disable-model-invocation: true` to the frontmatter of its `SKILL.md`, or set `"skillOverrides": {"lookback": "user-invocable-only"}` in your settings.
- **Codex:** set `policy.allow_implicit_invocation: false` in the skill's `agents/openai.yaml`. You can also switch the skill on or off with `skills.config` in `config.toml`.

## How it searches

1. **Handoffs and notes first.** It checks the current project's putdown handoffs, memory or notes folder, `docs/` and `notes/`, the Closed section of `OPEN-THREADS.md`, and the git log. If that doesn't answer it, it checks the same places in every other project you've worked in.
2. **Conversations as backup.** A bundled script, `scripts/sessions.py`, searches the saved conversations of both Claude Code and Codex. It finds your projects from that history, so there's nothing to configure. Each hit is labelled with its tool, date, project and session id.

A few details:

- A search never returns the conversation you're in right now.
- Script runs (`claude -p` and `codex exec`) are skipped, so only conversations you had yourself are searched.
- It only reads. The one thing it writes is a cache in `~/.cache/lookback/` (or `$LOOKBACK_CACHE_DIR`), so repeat searches are fast. It keeps one folder per history location and cache format, named like `claude-v1-<hash>`; a new format starts a fresh folder, and an older one can be deleted. The folder is private to your user, but it holds a copy of your conversation text, so treat it like the history itself.
- Inside Codex's sandbox the cache can't be written, so each run there reads all your history again. That's slower when the history is big, but the results are the same.
- Worktrees count as their project. A Claude Code worktree (`<repo>/.claude/worktrees/<name>`) counts as its repo. A Codex app worktree (`$CODEX_HOME/worktrees/<id>/<Project>`) counts as the checkout it came from, or by its project name once the worktree is gone.
- It needs Python 3.9 or newer. Older Codex sessions are stored compressed, and reading those directly needs Python 3.14. On older Python it uses Codex's own database copy of those sessions instead.
- History is found in the usual places: `~/.claude/projects` for Claude Code and `~/.codex` for Codex. Set `LOOKBACK_CLAUDE_DIR` or `CODEX_HOME` if yours live somewhere else.
