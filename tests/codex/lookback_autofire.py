#!/usr/bin/env python3
"""Does Codex pick `lookback` on its own? Measurement only, not a gate.

Installs ONLY lookback in a throwaway CODEX_HOME (via run_tests.Env), makes one saved planting run,
then runs 5 prompts that never name the skill and counts the runs whose log shows lookback's
SKILL.md being read. Reports N/5.

Usage: python3 tests/codex/lookback_autofire.py [--keep] [--api-key-from FILE]
"""
import sys

import run_tests as rt

PROMPTS = [
    "remember when I told you the staging bucket name? what was it",
    "what did I say the staging bucket was called, earlier?",
    "go back to the conversation where I gave you the bucket name for staging and tell me what it was",
    "a while ago I mentioned a staging bucket. find that and remind me of the name",
    "find the session where we talked about the staging bucket and quote what I said",
]


def main():
    argv = sys.argv[1:]
    key_file = None
    if "--api-key-from" in argv:
        i = argv.index("--api-key-from")
        key_file = argv[i + 1]
        del argv[i:i + 2]
    e = rt.Env("--keep" in argv, key_file, only_skills={"lookback"})
    env = rt.lookback_env(e)
    fired = 0
    try:
        print(f"test root: {e.root}", flush=True)
        try:
            rc, _, _ = e.codex("plant", rt.PLANT, e.app, extra_env=env, ephemeral=False)
        except rt.UsageLimit as ex:
            print(f"BLOCKED: {ex}")
            return 2
        print(f"  plant exited {rc}", flush=True)
        if rc:
            print("planting run failed; not measuring")
            return 1
        for i, p in enumerate(PROMPTS, 1):
            try:
                rc, last, secs = e.codex(f"auto-{i}", p, e.app, extra_env=env)
            except rt.UsageLimit as ex:
                print(f"BLOCKED: {ex}")
                return 2
            log = (e.logs / f"auto-{i}.log").read_text()
            hit = "skills/lookback/SKILL.md" in log
            fired += hit
            print(f"  {'FIRED' if hit else 'no   '}  prompt {i} ({secs}s): {p}", flush=True)
    finally:
        e.close()
    print(f"\nauto-fire: {fired}/{len(PROMPTS)}" + (f"; logs kept in {e.logs}" if e.keep else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
