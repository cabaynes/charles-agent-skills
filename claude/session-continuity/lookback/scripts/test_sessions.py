import json
import os
import tempfile
import unittest
from pathlib import Path

import sessions


def user(content, **extra):
    rec = {"type": "user", "timestamp": "2026-01-01T10:00:00Z", "cwd": "/work/proj",
           "message": {"role": "user", "content": content}}
    rec.update(extra)
    return rec


def agent(content, **extra):
    rec = {"type": "assistant", "timestamp": "2026-01-01T10:00:05Z",
           "message": {"role": "assistant", "content": content}}
    rec.update(extra)
    return rec


def fake_claude(root, folder, sid, records, entrypoint="cli", raw_tail=""):
    d = Path(root) / folder
    d.mkdir(parents=True, exist_ok=True)
    path = d / (sid + ".jsonl")
    lines = [json.dumps(dict(r, entrypoint=entrypoint)) for r in records]
    path.write_text("\n".join(lines) + "\n" + raw_tail)
    return path


class ClaudeReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "projects"
        self.addCleanup(self.tmp.cleanup)

    def read(self, records, **kw):
        return sessions.read_claude(fake_claude(self.root, "p", "s1", records, **kw))

    def test_claude_keeps_typed_and_prose(self):
        s = self.read([
            user("hello there"),
            user([{"type": "text", "text": "second"}, {"type": "tool_result", "content": "x"}]),
            agent([{"type": "thinking", "thinking": "hm"}, {"type": "text", "text": "answer"},
                   {"type": "tool_use", "name": "Bash", "input": {}}]),
        ])
        self.assertEqual([m["who"] for m in s["msgs"]], ["you", "you", "agent"])
        self.assertEqual([m["n"] for m in s["msgs"]], [1, 2, 3])
        self.assertEqual(s["msgs"][2]["text"], "answer")
        self.assertEqual(s["msgs"][0]["ts"], "2026-01-01T10:00:00Z")
        self.assertEqual((s["tool"], s["id"], s["cwd"]), ("claude", "s1", "/work/proj"))
        self.assertFalse(s["archived"])
        self.assertFalse(s["scripted"])

    def test_claude_drops_noise(self):
        noise = [
            user("hi", isSidechain=True),
            user("hi", isMeta=True),
            {"type": "system", "message": {"role": "user", "content": "hi"}},
            user([{"type": "tool_result", "content": "out"}]),
            user([{"type": "image", "source": {}}]),
            agent([{"type": "tool_use", "name": "X", "input": {}}]),
            agent([{"type": "thinking", "thinking": "hmm"}]),
            user("<command-name>/x</command-name>"),
            user("<local-command-stdout>ok</local-command-stdout>"),
            user("<bash-input>ls</bash-input>"),
            user("<system-reminder>stuff</system-reminder>"),
            user("<task-notification>done</task-notification>"),
            user("[Request interrupted by user]"),
            user("  \n<system-reminder>leading space</system-reminder>"),
        ]
        for i, rec in enumerate(noise):
            with self.subTest(i=i, rec=rec):
                p = fake_claude(self.root, "n", "noise%d" % i, [rec])
                self.assertEqual(sessions.read_claude(p)["msgs"], [])

    def test_claude_compact_summary(self):
        s = self.read([user("Summary of earlier work", isCompactSummary=True)])
        self.assertEqual([m["who"] for m in s["msgs"]], ["summary"])

    def test_claude_scripted_flag(self):
        self.assertTrue(self.read([user("hi")], entrypoint="sdk-cli")["scripted"])

    def test_claude_ignores_subagent_files(self):
        fake_claude(self.root, "p", "top", [user("top level")])
        fake_claude(self.root, "p/top/subagents", "agent-1", [user("sub")])
        ids = [s["id"] for s in sessions.claude_sessions(self.root, None)]
        self.assertEqual(ids, ["top"])

    def test_claude_truncated_last_line(self):
        p = fake_claude(self.root, "p", "s1", [user("kept")], raw_tail='{"type": "user", "mess')
        s = sessions.read_claude(p)
        self.assertEqual([m["text"] for m in s["msgs"]], ["kept"])

    def test_claude_missing_root_is_silent(self):
        import io
        import contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(list(sessions.claude_sessions(self.root / "nope", None)), [])
        self.assertEqual(err.getvalue(), "")

    def test_claude_unreadable_root_warns_once(self):
        f = Path(self.tmp.name) / "afile"
        f.write_text("x")
        import io
        import contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(list(sessions.claude_sessions(f, None)), [])
        self.assertEqual(err.getvalue(),
                         "lookback: couldn't read claude history at %s (format changed?)\n" % f)


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def sess(self):
        return {"tool": "claude", "id": "k", "cwd": "", "scripted": False, "archived": False,
                "msgs": [{"n": 1, "ts": "t", "who": "you", "text": "hi"}]}

    def test_cache_reused_then_refreshed(self):
        folder = self.base / "cache"
        folder.mkdir()
        calls = []

        def build():
            calls.append(1)
            return self.sess()

        mt = 1000.0
        a = sessions.cached("k", mt, build, folder)
        b = sessions.cached("k", mt, build, folder)
        self.assertEqual(a, b)
        self.assertEqual(len(calls), 1)
        sessions.cached("k", os.path.getmtime(folder / "k.jsonl") + 100, build, folder)
        self.assertEqual(len(calls), 2)

    def test_cache_private_and_optional(self):
        root = self.base / "projects"
        fake_claude(root, "p", "s1", [user("hi")])
        cache = self.base / "c"
        out = list(sessions.claude_sessions(root, cache))
        self.assertEqual(len(out[0]["msgs"]), 1)
        self.assertEqual(os.stat(cache).st_mode & 0o777, 0o700)
        sub = [d for d in cache.iterdir()]
        self.assertEqual(len(sub), 1)
        self.assertRegex(sub[0].name, r"^claude-[0-9a-f]{8}$")
        self.assertEqual(os.stat(sub[0]).st_mode & 0o777, 0o700)
        self.assertTrue((sub[0] / "s1.jsonl").exists())

    def test_cache_sees_append_made_during_build(self):
        root = self.base / "projects"
        path = fake_claude(root, "p", "s1", [user("first")])
        old = os.stat(path).st_mtime - 100
        os.utime(path, (old, old))
        cache = self.base / "c"
        real = sessions.read_claude

        def racing(p):
            session = real(p)
            with open(p, "a") as f:  # session written after we read it
                f.write(json.dumps(user("second")) + "\n")
            os.utime(p, (old + 1, old + 1))  # newer than before, still older than the cache write
            return session

        sessions.read_claude = racing
        try:
            first = list(sessions.claude_sessions(root, cache))
        finally:
            sessions.read_claude = real
        self.assertEqual(len(first[0]["msgs"]), 1)
        second = list(sessions.claude_sessions(root, cache))
        self.assertEqual([m["text"] for m in second[0]["msgs"]], ["first", "second"])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root ignores modes")
    def test_cache_unwritable_falls_back(self):
        root = self.base / "projects"
        fake_claude(root, "p", "s1", [user("hi")])
        ro = self.base / "ro"
        ro.mkdir()
        ro.chmod(0o500)
        self.addCleanup(ro.chmod, 0o700)
        out = list(sessions.claude_sessions(root, ro / "inner"))
        self.assertEqual(len(out[0]["msgs"]), 1)


if __name__ == "__main__":
    unittest.main()
