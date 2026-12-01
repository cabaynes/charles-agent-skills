import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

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

    def test_claude_injected_blocks_dropped_per_block(self):
        s = self.read([
            user([{"type": "text", "text": "<ide_opened_file>The user opened a.py</ide_opened_file>"},
                  {"type": "text", "text": "fix the retry loop"}]),
            user([{"type": "text", "text": "keep this"},
                  {"type": "text", "text": "<system-reminder>x</system-reminder>"}]),
            user("<ide_selection>some lines</ide_selection>"),
            user([{"type": "text", "text": " <ide_selection>x</ide_selection>"}]),
            agent([{"type": "text", "text": "<ide_ in prose stays"}]),
        ])
        self.assertEqual([(m["who"], m["text"]) for m in s["msgs"]],
                         [("you", "fix the retry loop"), ("you", "keep this"),
                          ("agent", "<ide_ in prose stays")])

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root ignores modes")
    def test_claude_root_under_unreadable_folder_fails_soft(self):
        locked = Path(self.tmp.name) / "locked"
        fake_claude(locked / "projects", "p", "s1", [user("hi")])
        locked.chmod(0o000)
        self.addCleanup(locked.chmod, 0o700)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(list(sessions.claude_sessions(locked / "projects", None)), [])
        self.assertEqual(err.getvalue(), "lookback: couldn't read claude history at %s "
                         "(format changed?)\n" % (locked / "projects"))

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
        self.assertRegex(sub[0].name, r"^claude-v%d-[0-9a-f]{8}$" % sessions.CACHE_VERSION)
        self.assertEqual(os.stat(sub[0]).st_mode & 0o777, 0o700)
        self.assertTrue((sub[0] / "s1.jsonl").exists())

    def test_cache_version_in_folder_name(self):
        root = self.base / "projects"
        fake_claude(root, "p", "s1", [user("hi")])
        cache = self.base / "c"
        list(sessions.claude_sessions(root, cache))
        with mock.patch.object(sessions, "CACHE_VERSION", sessions.CACHE_VERSION + 1):
            list(sessions.claude_sessions(root, cache))
        names = sorted(d.name.split("-")[1] for d in cache.iterdir())
        self.assertEqual(names, ["v%d" % sessions.CACHE_VERSION,
                                 "v%d" % (sessions.CACHE_VERSION + 1)])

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

def cx_msg(role, text, ts="2026-11-12T10:00:00.000Z"):
    kind = "output_text" if role == "assistant" else "input_text"
    return {"timestamp": ts, "type": "response_item",
            "payload": {"type": "message", "role": role, "content": [{"type": kind, "text": text}]}}


def fake_codex_rollout(home, tid, cwd="/work/proj", source="vscode", items=(), compress=False,
                       folder="sessions", raw_tail=""):
    d = Path(home) / folder / "2026" / "11" / "12"
    d.mkdir(parents=True, exist_ok=True)
    meta = {"timestamp": "2026-11-12T09:59:00.000Z", "type": "session_meta",
            "payload": {"id": tid, "cwd": cwd, "source": source}}
    body = "\n".join(json.dumps(r) for r in [meta] + list(items)) + "\n" + raw_tail
    name = "rollout-2026-11-12T10-00-00-%s.jsonl" % tid
    if compress:
        import compression.zstd as z
        path = d / (name + ".zst")
        path.write_bytes(z.compress(body.encode()))
    else:
        path = d / name
        path.write_text(body)
    return path


def fake_codex_db(home, threads, items, wal=False):
    """threads: [(id, cwd, source, archived)]; items: [(thread_id, item_dict, created_at_ms)].
    Returns the open writer connections (caller closes them)."""
    import sqlite3
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)
    st = sqlite3.connect(home / "state_5.sqlite")
    th = sqlite3.connect(home / "thread_history_1.sqlite")
    if wal:
        st.execute("PRAGMA journal_mode=WAL")
        th.execute("PRAGMA journal_mode=WAL")
    st.execute("CREATE TABLE threads (id TEXT PRIMARY KEY, rollout_path TEXT NOT NULL DEFAULT '',"
               " source TEXT NOT NULL, cwd TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0)")
    th.execute("CREATE TABLE thread_items (thread_id TEXT NOT NULL, turn_id TEXT NOT NULL,"
               " item_id TEXT NOT NULL, rollout_ordinal INTEGER NOT NULL,"
               " created_at_ms INTEGER NOT NULL, item_json TEXT NOT NULL,"
               " PRIMARY KEY (thread_id, turn_id, item_id))")
    for tid, cwd, source, archived in threads:
        st.execute("INSERT INTO threads (id, source, cwd, archived) VALUES (?,?,?,?)",
                   (tid, source, cwd, archived))
    for i, (tid, item, ms) in enumerate(items):
        th.execute("INSERT INTO thread_items VALUES (?,?,?,?,?,?)",
                   (tid, "t1", "i%d" % i, i, ms, json.dumps(item)))
    st.commit()
    th.commit()
    return st, th


def db_user(text):
    return {"type": "userMessage", "id": "u", "content": [{"type": "text", "text": text,
                                                           "text_elements": []}]}


def db_agent(text):
    return {"type": "agentMessage", "id": "a", "text": text}


class CodexReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "codex"
        self.addCleanup(self.tmp.cleanup)

    def all_sessions(self):
        return list(sessions.codex_sessions(self.home, None))

    def test_codex_rollout_roles(self):
        p = fake_codex_rollout(self.home, "abc", items=[
            cx_msg("developer", "rules"), cx_msg("user", "question", "2026-11-12T10:00:01Z"),
            cx_msg("assistant", "reply", "2026-11-12T10:00:02Z")])
        s = sessions.read_codex_rollout(p)
        self.assertEqual([(m["n"], m["who"], m["text"]) for m in s["msgs"]],
                         [(1, "you", "question"), (2, "agent", "reply")])
        self.assertEqual(s["msgs"][0]["ts"], "2026-11-12T10:00:01Z")
        self.assertEqual((s["tool"], s["id"], s["cwd"], s["archived"], s["scripted"]),
                         ("codex", "abc", "/work/proj", False, False))

    def test_codex_injected_context_skipped(self):
        p = fake_codex_rollout(self.home, "abc", items=[
            cx_msg("user", "<environment_context>cwd</environment_context>"),
            cx_msg("user", "<app-context>x</app-context>"),
            cx_msg("user", "  # AGENTS.md instructions for /x\nbe nice"),
            cx_msg("user", "<plugins>x</plugins>")])
        self.assertEqual(sessions.read_codex_rollout(p)["msgs"], [])

    def test_codex_exec_is_scripted(self):
        p = fake_codex_rollout(self.home, "abc", source="exec", items=[cx_msg("user", "hi")])
        self.assertTrue(sessions.read_codex_rollout(p)["scripted"])

    def test_codex_id_from_filename_when_meta_lacks_it(self):
        p = fake_codex_rollout(self.home, "abc-123", items=[cx_msg("user", "hi")])
        lines = p.read_text().splitlines()
        meta = json.loads(lines[0])
        del meta["payload"]["id"]
        p.write_text("\n".join([json.dumps(meta)] + lines[1:]) + "\n")
        self.assertEqual(sessions.read_codex_rollout(p)["id"], "abc-123")

    def test_codex_compacted_record_is_summary(self):
        rec = {"timestamp": "t", "type": "compacted",
               "payload": {"message": "earlier work", "replacement_history": []}}
        empty = {"timestamp": "t", "type": "compacted", "payload": {"message": ""}}
        p = fake_codex_rollout(self.home, "abc", items=[empty, rec])
        self.assertEqual([(m["who"], m["text"]) for m in sessions.read_codex_rollout(p)["msgs"]],
                         [("summary", "earlier work")])

    @unittest.skipIf(sessions.zstd is None, "compression.zstd needs Python 3.14")
    def test_codex_zst_read_when_available(self):
        items = [cx_msg("user", "q"), cx_msg("assistant", "a")]
        plain = sessions.read_codex_rollout(fake_codex_rollout(self.home, "p1", items=items))
        comp = sessions.read_codex_rollout(
            fake_codex_rollout(self.home, "p1", items=items, compress=True))
        self.assertEqual(plain["msgs"], comp["msgs"])
        self.assertEqual(len(plain["msgs"]), 2)

    def test_codex_truncated_last_line(self):
        p = fake_codex_rollout(self.home, "abc", items=[cx_msg("user", "whole")],
                               raw_tail='{"timestamp": "t", "type": "response_item", "pay')
        self.assertEqual([m["text"] for m in sessions.read_codex_rollout(p)["msgs"]], ["whole"])

    def test_codex_db_fallback(self):
        path = fake_codex_rollout(self.home, "t1", items=[cx_msg("user", "FILE")])
        path.rename(str(path) + ".zst")  # never decompressed while zstd is patched out
        conns = fake_codex_db(self.home, [("t1", "/db/cwd", "exec", 1)], [
            ("t1", db_user("asked"), 1760000000000), ("t1", db_agent("answered"), 1760000001000),
            ("t1", {"type": "contextCompaction", "id": "c"}, 1760000002000),
            ("t1", {"type": "commandExecution", "id": "x"}, 1760000003000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        saved, sessions.zstd = sessions.zstd, None
        try:
            out = self.all_sessions()
        finally:
            sessions.zstd = saved
        self.assertEqual(len(out), 1)
        s = out[0]
        self.assertEqual([(m["who"], m["text"]) for m in s["msgs"]],
                         [("you", "asked"), ("agent", "answered")])
        self.assertEqual((s["cwd"], s["scripted"], s["archived"]), ("/db/cwd", True, True))
        self.assertRegex(s["msgs"][0]["ts"], r"^2025-10-\d\dT\d\d:\d\d:\d\d")

    def test_codex_db_compaction_text_only_when_present(self):
        conns = fake_codex_db(self.home, [("t5", "/c", "vscode", 0)], [
            ("t5", {"type": "contextCompaction", "id": "c1"}, 1760000000000),
            ("t5", {"type": "contextCompaction", "id": "c2", "text": "earlier work"}, 1760000001000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        out = self.all_sessions()
        self.assertEqual([(m["who"], m["text"]) for m in out[0]["msgs"]],
                         [("summary", "earlier work")])

    def test_codex_warns_only_when_needed_history_unreadable(self):
        import io
        import contextlib
        path = fake_codex_rollout(self.home, "t1", items=[cx_msg("user", "FILE")])
        path.rename(str(path) + ".zst")
        conns = fake_codex_db(self.home, [("t1", "/c", "vscode", 0)],
                              [("t1", db_user("asked"), 1760000000000)])
        for c in conns:
            c.close()
        (self.home / "state_5.sqlite").write_bytes(b"garbage" * 100)
        saved, sessions.zstd = sessions.zstd, None
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                out = self.all_sessions()
        finally:
            sessions.zstd = saved
        self.assertEqual([m["text"] for m in out[0]["msgs"]], ["asked"])
        self.assertEqual(err.getvalue(), "")

    def test_codex_mixed_parts_filtered_per_part(self):
        def two(first, second):
            return {"timestamp": "t", "type": "response_item", "payload": {
                "type": "message", "role": "user", "content": [
                    {"type": "input_text", "text": first}, {"type": "input_text", "text": second}]}}
        p = fake_codex_rollout(self.home, "abc", items=[
            two("real words", "<environment_context>x</environment_context>"),
            two("<environment_context>x</environment_context>", "more real")])
        self.assertEqual([m["text"] for m in sessions.read_codex_rollout(p)["msgs"]],
                         ["real words", "more real"])

    def test_codex_db_user_injected_context_skipped(self):
        conns = fake_codex_db(self.home, [("t7", "/c", "vscode", 0)], [
            ("t7", db_user("<environment_context>x</environment_context>"), 1760000000000),
            ("t7", {"type": "userMessage", "id": "m", "content": [
                {"type": "text", "text": "kept"},
                {"type": "text", "text": "# AGENTS.md instructions for /x"}]}, 1760000001000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        out = self.all_sessions()
        self.assertEqual([(m["who"], m["text"]) for m in out[0]["msgs"]], [("you", "kept")])

    def test_codex_db_home_with_uri_characters(self):
        home = Path(self.tmp.name) / "co#dex?x%41"
        conns = fake_codex_db(home, [("t9", "/c", "vscode", 0)],
                              [("t9", db_user("hi"), 1760000000000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = list(sessions.codex_sessions(home, None))
        self.assertEqual([(s["id"], len(s["msgs"])) for s in out], [("t9", 1)])
        self.assertEqual(err.getvalue(), "")

    @unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root ignores modes")
    def test_codex_unreadable_home_warns(self):
        fake_codex_rollout(self.home, "t1", items=[cx_msg("user", "hi")])
        self.home.chmod(0o000)
        self.addCleanup(self.home.chmod, 0o700)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.all_sessions(), [])
        self.assertEqual(len(err.getvalue().splitlines()), 1)
        self.assertIn("couldn't read codex history", err.getvalue())

    def test_codex_db_only_thread_without_file(self):
        conns = fake_codex_db(self.home, [("t9", "/c", "vscode", 0)],
                              [("t9", db_user("hi"), 1760000000000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        out = self.all_sessions()
        self.assertEqual([(s["id"], len(s["msgs"])) for s in out], [("t9", 1)])

    def test_codex_merge_prefers_file(self):
        fake_codex_rollout(self.home, "t1", cwd="/file/cwd", items=[cx_msg("user", "from file")])
        conns = fake_codex_db(self.home, [("t1", "/db/cwd", "vscode", 1)],
                              [("t1", db_user("from db"), 1760000000000)])
        self.addCleanup(lambda: [c.close() for c in conns])
        out = self.all_sessions()
        self.assertEqual(len(out), 1)
        self.assertEqual([m["text"] for m in out[0]["msgs"]], ["from file"])
        self.assertEqual(out[0]["cwd"], "/file/cwd")
        self.assertTrue(out[0]["archived"])

    def test_codex_db_sees_wal(self):
        conns = fake_codex_db(self.home, [("old", "/c", "vscode", 0)], [], wal=True)
        self.addCleanup(lambda: [c.close() for c in conns])
        st, th = conns
        st.execute("INSERT INTO threads (id, source, cwd, archived) VALUES ('newest','vscode','/c',0)")
        th.execute("INSERT INTO thread_items VALUES ('newest','t','i',0,1760000000000,?)",
                   (json.dumps(db_user("fresh")),))
        st.commit()
        th.commit()
        self.assertTrue((self.home / "state_5.sqlite-wal").exists())
        ids = {s["id"]: s for s in self.all_sessions()}
        self.assertEqual([m["text"] for m in ids["newest"]["msgs"]], ["fresh"])

    def test_codex_archived_sessions_folder(self):
        fake_codex_rollout(self.home, "arch", items=[cx_msg("user", "old")],
                           folder="archived_sessions")
        self.assertEqual([s["id"] for s in self.all_sessions()], ["arch"])

    def test_codex_unreadable_history_warns(self):
        import io
        import contextlib
        self.home.mkdir()
        (self.home / "state_5.sqlite").write_bytes(b"this is not a database" * 100)
        (self.home / "thread_history_1.sqlite").write_bytes(b"neither is this" * 100)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = self.all_sessions()
        self.assertEqual(out, [])
        lines = err.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^lookback: couldn't read codex history at .* \(format changed\?\)$")

    def test_codex_corrupt_db_silent_when_files_readable(self):
        import io
        import contextlib
        fake_codex_rollout(self.home, "t1", items=[cx_msg("user", "hi")])
        (self.home / "state_5.sqlite").write_bytes(b"garbage" * 100)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = self.all_sessions()
        self.assertEqual(len(out), 1)
        self.assertEqual(err.getvalue(), "")

    def test_codex_missing_home_is_silent(self):
        import io
        import contextlib
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.all_sessions(), [])
        self.assertEqual(err.getvalue(), "")

    def test_codex_cache_keyed_by_thread_id(self):
        fake_codex_rollout(self.home, "t1", items=[cx_msg("user", "hi")])
        cache = Path(self.tmp.name) / "c"
        list(sessions.codex_sessions(self.home, cache))
        sub = list(cache.iterdir())
        self.assertRegex(sub[0].name, r"^codex-v%d-[0-9a-f]{8}$" % sessions.CACHE_VERSION)
        self.assertTrue((sub[0] / "t1.jsonl").exists())


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.claude, self.home, self.cache = base / "projects", base / "codex", base / "cache"
        env = {"LOOKBACK_CLAUDE_DIR": str(self.claude), "CODEX_HOME": str(self.home),
               "LOOKBACK_CACHE_DIR": str(self.cache)}
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "CODEX_SESSION_ID"):
            os.environ.pop(name, None)
        self.set_tz("UTC")
        self.clear_caches()

    def clear_caches(self):
        sessions.project_key.cache_clear()
        sessions._main_repo.cache_clear()

    def set_tz(self, name):
        old = os.environ.get("TZ")
        os.environ["TZ"] = name
        time.tzset()

        def restore():
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            time.tzset()
        self.addCleanup(restore)

    def add(self, sid, msgs, cwd="/work/proj", **kw):
        """msgs: [(who, text, ts)] written as one Claude session."""
        recs = [(user if who == "you" else agent)(text, timestamp=ts, cwd=cwd)
                for who, text, ts in msgs]
        return fake_claude(self.claude, "p", sid, recs, **kw)

    def search(self, terms, scope="all", since=None, until=None, limit=10, scripted=False):
        return sessions.search(terms, scope, since, until, limit, scripted)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = sessions.main(list(argv))
            except SystemExit as e:
                code = e.code
        return code or 0, out.getvalue(), err.getvalue()

    def test_all_terms_required_and_ranked(self):
        self.add("s1", [("you", "alpha beta", "2026-01-01T10:00:00Z"),
                        ("you", "alpha beta alpha", "2026-01-02T10:00:00Z"),
                        ("you", "alpha beta", "2026-01-03T10:00:00Z"),
                        ("you", "alpha only", "2026-01-04T10:00:00Z")])
        hits, fallback = self.search(["Alpha", "beta"])
        self.assertFalse(fallback)
        self.assertEqual([(h["date"], h["score"]) for h in hits],
                         [("2026-01-02", 3), ("2026-01-03", 2), ("2026-01-01", 2)])
        self.assertEqual((hits[0]["tool"], hits[0]["project"], hits[0]["id"], hits[0]["who"],
                          hits[0]["n"]), ("claude", "proj", "s1", "you", 2))
        self.assertEqual(len(self.search(["alpha", "beta"], limit=1)[0]), 1)

    def test_any_term_fallback(self):
        self.add("s1", [("you", "alpha here", "2026-01-01T10:00:00Z"),
                        ("agent", "beta there", "2026-01-02T10:00:00Z")])
        hits, fallback = self.search(["alpha", "beta"])
        self.assertTrue(fallback)
        self.assertEqual(len(hits), 2)
        code, out, _ = self.run_cli("search", "alpha", "beta", "--project", "all")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0],
                         "(no message has all terms; showing any-term matches)")

    def test_terms_are_literal(self):
        self.add("s1", [("you", "run $(date) now", "2026-01-01T10:00:00Z"),
                        ("you", "run date now", "2026-01-02T10:00:00Z"),
                        ("you", "C++ and [x] done", "2026-01-03T10:00:00Z")])
        self.assertEqual([h["n"] for h in self.search(["$(date"])[0]], [1])
        self.assertEqual([h["n"] for h in self.search(["c++"])[0]], [3])
        self.assertEqual([h["n"] for h in self.search(["[x]"])[0]], [3])
        self.assertEqual(self.search([".*"])[0], [])

    def test_project_key_subdir_and_worktree(self):
        self.assertEqual(sessions.project_key("/x/proj/.claude/worktrees/feat"),
                         sessions.project_key("/x/Proj"))
        # a Codex app worktree is $CODEX_HOME/worktrees/<id>/<Project>, not inside the repo
        self.assertEqual(sessions.project_key("/x/u/.codex/worktrees/a1b2/MyRepo/sub"),
                         "/x/u/.codex/worktrees/a1b2/myrepo")
        self.assertEqual(sessions.project_key("/x/Proj/"), "/x/proj")
        repo = Path(self.tmp.name) / "repo"
        (repo / "sub" / "deep").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        want = sessions.project_key(os.path.realpath(repo))
        self.assertEqual(sessions.current_key(str(repo / "sub" / "deep")), want)
        plain = Path(self.tmp.name) / "plain"
        plain.mkdir()
        self.assertEqual(sessions.current_key(str(plain)), sessions.project_key(str(plain)))

    def test_project_scope_includes_subfolders_and_worktrees(self):
        self.add("a", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/Proj")
        self.add("b", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/proj/sub")
        self.add("c", [("you", "needle", "2026-01-01T10:00:00Z")],
                 cwd="/x/proj/.claude/worktrees/feat")
        self.add("d", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/projother")
        ids = lambda scope: sorted(h["id"] for h in self.search(["needle"], scope)[0])
        self.assertEqual(ids("/x/proj"), ["a", "b", "c"])
        self.assertEqual(ids("proj"), ["a", "c"])
        self.assertEqual(ids("all"), ["a", "b", "c", "d"])
        self.assertEqual(sorted(h["id"] for h in sessions.search(
            ["needle"], "all", None, None, 10, False, exclude="/x/proj")[0]), ["d"])

    def test_codex_app_worktree_gone(self):
        cwd = "/x/u/.codex/worktrees/a1b2/myrepo"
        self.assertEqual(sessions._label(cwd), "myrepo")
        self.assertEqual(sessions._label(cwd + "/sub/dir"), "myrepo")
        self.assertEqual(sessions._label("/x/proj/.claude/worktrees/feat/sub"), "proj")
        self.assertEqual(sessions._label("/x/proj/"), "proj")
        with mock.patch.dict(os.environ, {"CODEX_HOME": "/data/cx"}):  # custom home name
            self.assertEqual(sessions._label("/data/cx/worktrees/9f/Shop/web"), "Shop")
            self.assertIsNone(sessions._codex_worktree("/data/cxother/worktrees/9f/Shop"))
        fake_codex_rollout(self.home, "wt1", cwd=cwd + "/sub", items=[cx_msg("user", "needle")])
        self.add("other", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/u/elsewhere")
        hits, _ = self.search(["needle"], "myrepo")
        self.assertEqual([(h["id"], h["project"]) for h in hits], [("wt1", "myrepo")])
        self.assertEqual([h["id"] for h in self.search(["needle"], "/src/myrepo")[0]], ["wt1"])
        self.assertEqual([h["id"] for h in self.search(["needle"], "/src/notmyrepo")[0]], [])
        self.assertEqual([h["id"] for h in self.search(["needle"], "u")[0]], [])  # never the home
        out = self.run_cli("search", "needle", "--project", "myrepo")[1]
        self.assertIn(" · codex · myrepo · wt1 · you #1 · ", out)

    def test_codex_app_worktree_resolves_to_main_checkout(self):
        base = Path(os.path.realpath(self.tmp.name))
        repo = base / "src" / "myrepo"
        repo.mkdir(parents=True)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(git + ["init", "-q", str(repo)], check=True)
        subprocess.run(git + ["-C", str(repo), "commit", "-q", "--allow-empty", "-m", "x"],
                       check=True)
        wt = Path(os.path.realpath(self.home)) / "worktrees" / "a1b2" / "myrepo"
        subprocess.run(git + ["-C", str(repo), "worktree", "add", "-q", "--detach", str(wt)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (wt / "sub").mkdir()
        key = sessions.project_key(str(repo))
        self.assertEqual(sessions.project_key(str(wt)), key)
        self.assertEqual(sessions.project_key(str(wt / "sub")), key)
        self.assertEqual(sessions._main_repo.cache_info().misses, 1)  # one git call per worktree
        self.assertEqual(sessions.current_key(str(wt / "sub")), key)  # run from the worktree
        fake_codex_rollout(self.home, "wt1", cwd=str(wt / "sub"), items=[cx_msg("user", "needle")])
        hits, _ = self.search(["needle"], key)
        self.assertEqual([(h["id"], h["project"]) for h in hits], [("wt1", "myrepo")])
        self.assertEqual(sessions.projects(), [(str(repo), "2026-11-12")])
        # once the worktree is removed, it is matched by project name only
        shutil.rmtree(wt)
        self.clear_caches()
        self.assertEqual([h["id"] for h in self.search(["needle"], key)[0]], ["wt1"])
        self.assertEqual(sessions.projects(), [])
        with mock.patch.object(os, "getcwd", return_value=str(repo)):
            out = self.run_cli("search", "needle")[1].splitlines()
        self.assertEqual(out[0], "== this project ==")
        self.assertIn(" · codex · myrepo · wt1 · you #1 · ", out[1])
        self.assertEqual(out[2:], ["== other projects =="])

    def test_searches_both_tools(self):
        self.add("cl", [("you", "needle in claude", "2026-01-01T10:00:00Z")])
        fake_codex_rollout(self.home, "cx1", items=[cx_msg("user", "needle in codex")])
        hits, _ = self.search(["needle"])
        self.assertEqual(sorted((h["tool"], h["id"]) for h in hits),
                         [("claude", "cl"), ("codex", "cx1")])
        code, out, _ = self.run_cli("search", "needle", "--project", "all")
        self.assertEqual(code, 0)
        self.assertIn("2026-11-12 · codex · proj · cx1 · you #1 · ", out)
        self.assertIn("2026-01-01 · claude · proj · cl · you #1 · ", out)

    def test_scripted_excluded_unless_flag(self):
        self.add("s1", [("you", "needle", "2026-01-01T10:00:00Z")], entrypoint="sdk-cli")
        fake_codex_rollout(self.home, "cx", source="exec", items=[cx_msg("user", "needle")])
        self.assertEqual(self.search(["needle"])[0], [])
        self.assertEqual(len(self.search(["needle"], scripted=True)[0]), 2)
        self.assertEqual(self.run_cli("search", "needle", "--project", "all")[1], "")
        out = self.run_cli("search", "needle", "--project", "all", "--include-scripted")[1]
        self.assertEqual(len(out.splitlines()), 2)

    def test_excludes_running_claude_session(self):
        self.add("run1", [("you", "needle", "2026-01-01T10:00:00Z")])
        self.add("old1", [("you", "needle", "2026-01-01T10:00:00Z")])
        os.environ["CLAUDE_CODE_SESSION_ID"] = "run1"
        self.assertEqual([h["id"] for h in self.search(["needle"])[0]], ["old1"])
        self.assertEqual(self.run_cli("show", "run1", "--around", "1")[0], 1)

    def test_excludes_running_codex_thread(self):
        # CODEX_THREAD_ID (and CODEX_SESSION_ID) carry the running thread's id
        fake_codex_rollout(self.home, "thr-run", items=[cx_msg("user", "needle")])
        fake_codex_rollout(self.home, "thr-old", items=[cx_msg("user", "needle")])
        os.environ["CODEX_THREAD_ID"] = "thr-run"
        self.assertEqual([h["id"] for h in self.search(["needle"])[0]], ["thr-old"])
        del os.environ["CODEX_THREAD_ID"]
        os.environ["CODEX_SESSION_ID"] = "thr-old"
        self.assertEqual([h["id"] for h in self.search(["needle"])[0]], ["thr-run"])

    def test_dates_are_local(self):
        self.set_tz("America/Los_Angeles")
        self.add("s1", [("you", "needle", "2026-11-01T06:30:00Z")])
        hits, _ = self.search(["needle"], until="2026-10-31")
        self.assertEqual([h["date"] for h in hits], ["2026-10-31"])
        self.assertEqual(self.search(["needle"], since="2026-11-01")[0], [])
        self.assertEqual(len(self.search(["needle"], since="2026-10-31", until="2026-10-31")[0]), 1)
        out = self.run_cli("search", "needle", "--project", "all", "--until", "2026-10-31")[1]
        self.assertTrue(out.startswith("2026-10-31 · "))
        self.assertEqual(self.run_cli("show", "s1", "--around", "1")[1].splitlines()[0],
                         "#1 · you · 2026-10-31 23:30")

    def test_excerpt_is_short(self):
        self.add("s1", [("you", "x" * 25000 + " Needle " + "y\n\n  z" * 8000,
                         "2026-01-01T10:00:00Z")])
        hit = self.search(["needle"])[0][0]
        self.assertLessEqual(len(hit["excerpt"]), 220)
        self.assertIn("Needle", hit["excerpt"])
        self.assertTrue(hit["excerpt"].startswith("…") and hit["excerpt"].endswith("…"))
        self.assertNotIn("\n", hit["excerpt"])

    def test_show_window_and_cap(self):
        self.add("s1", [("you" if i % 2 else "agent", "msg%d" % i, "2026-01-01T10:00:00Z")
                        for i in range(1, 9)] + [("you", "z" * 5000, "2026-01-01T10:00:00Z")])
        self.assertEqual([m["n"] for m in sessions.show("s1", 5, 2, 1)], [3, 4, 5, 6])
        self.assertEqual([m["n"] for m in sessions.show("s1", 1, 3, 3)], [1, 2, 3, 4])
        code, out, _ = self.run_cli("show", "s1", "--around", "9", "--before", "0")
        self.assertEqual(code, 0)
        self.assertIn("#9 · you · 2026-01-01", out)
        self.assertTrue(out.rstrip().endswith("z" * 1500 + " … (+3500 chars)"))

    def test_show_outside_session_exits_1(self):
        self.add("s1", [("you", "one", "2026-01-01T10:00:00Z"), ("agent", "two", "2026-01-01T10:00:01Z")])
        code, out, err = self.run_cli("show", "s1", "--around", "40")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "lookback: no messages in that range (the session has 2)\n")
        self.assertEqual(self.run_cli("show", "s1", "--around", "4", "--before", "2")[0], 0)

    def test_lone_surrogate_does_not_kill_printing(self):
        p = fake_claude(self.claude, "p", "s1", [])
        p.write_text(json.dumps(user("needle \ud800 here")) + "\n")  # JSON keeps the \ud800 escape
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        script = str(Path(sessions.__file__).resolve())
        for argv in (["search", "needle", "--project", "all"], ["show", "s1", "--around", "1"]):
            r = subprocess.run([sys.executable, script] + argv, env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(b"needle ? here", r.stdout)

    def test_show_ambiguous_prefix_exits_2(self):
        self.add("abc111", [("you", "one", "2026-01-01T10:00:00Z")])
        self.add("abc222", [("you", "two", "2026-01-01T10:00:00Z")], entrypoint="sdk-cli")
        code, out, err = self.run_cli("show", "abc", "--around", "1")
        self.assertEqual(code, 2)
        self.assertIn("abc111", out + err)
        self.assertIn("abc222", out + err)  # scripted ids resolve too
        self.assertEqual(self.run_cli("show", "abc2", "--around", "1")[0], 0)
        code, _, err = self.run_cli("show", "zzz", "--around", "1")
        self.assertEqual(code, 1)
        self.assertEqual(len(err.splitlines()), 1)

    def test_projects_existing_deduped_newest_first(self):
        base = Path(self.tmp.name)
        repo, other = base / "repo", base / "other"
        (repo / "sub").mkdir(parents=True)
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        self.add("a", [("you", "x", "2026-03-01T10:00:00Z")], cwd=str(repo))
        self.add("b", [("you", "x", "2026-03-05T10:00:00Z")], cwd=str(repo / "sub"))
        self.add("c", [("you", "x", "2026-02-01T10:00:00Z")], cwd=str(other))
        self.add("d", [("you", "x", "2026-04-01T10:00:00Z")], cwd=str(base / "gone"))
        self.add("e", [("you", "x", "2026-05-01T10:00:00Z")], cwd=str(other), entrypoint="sdk-cli")
        self.add("f", [("you", "x", "2026-01-01T10:00:00Z")],
                 cwd=str(repo) + "/.claude/worktrees/feat")
        self.assertEqual(sessions.projects(),
                         [(os.path.realpath(repo), "2026-03-05"), (str(other), "2026-02-01")])
        code, out, _ = self.run_cli("projects")
        self.assertEqual(out.splitlines()[0], "2026-03-05  %s" % os.path.realpath(repo))

    def test_oldest_per_tool(self):
        self.add("a", [("you", "x", "2026-03-01T10:00:00Z")])
        self.add("b", [("you", "x", "2026-01-15T10:00:00Z")])
        self.add("c", [("you", "x", "2025-12-01T10:00:00Z")], entrypoint="sdk-cli")
        self.assertEqual(sessions.oldest(), {"claude": "2026-01-15"})
        fake_codex_rollout(self.home, "cx", items=[cx_msg("user", "q", "2026-02-02T10:00:00Z")])
        self.assertEqual(sessions.oldest(), {"claude": "2026-01-15", "codex": "2026-02-02"})
        code, out, _ = self.run_cli("oldest")
        self.assertEqual(out.splitlines(), ["claude 2026-01-15", "codex 2026-02-02"])

    def test_printed_ids_are_unique_prefixes(self):
        a, b = "01a2309b-0001-aaaa", "01a2309b-0002-bbbb"
        fake_codex_rollout(self.home, a, items=[cx_msg("user", "needle")])
        fake_codex_rollout(self.home, b, items=[cx_msg("user", "needle")])
        self.add("zzzzzzzz1", [("you", "needle", "2026-01-01T10:00:00Z")])
        self.add("zzzzzzzz2", [("you", "x", "2026-01-01T10:00:00Z")], entrypoint="sdk-cli")
        self.add("solo1234xx", [("you", "needle", "2026-01-01T10:00:00Z")])
        out = self.run_cli("search", "needle", "--project", "all")[1]
        printed = [l.split(" · ")[3] for l in out.splitlines()]
        self.assertEqual(len(printed), 4)
        self.assertIn("solo1234", printed)  # already unique: stays 8 chars
        self.assertIn("zzzzzzzz1", printed)  # shares 8 with a scripted session
        for p in printed:
            code, shown, _ = self.run_cli("show", p, "--around", "1")
            self.assertEqual(code, 0, p)
        self.assertEqual(sorted(p for p in printed if p.startswith("01a2309b")),
                         ["01a2309b-0001", "01a2309b-0002"])

    def test_cli_project_name_path_and_bad_args(self):
        self.add("p1", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/Alpha")
        self.add("p2", [("you", "needle", "2026-01-02T10:00:00Z")], cwd="/y/beta")
        out = self.run_cli("search", "needle", "--project", "ALPHA")[1]
        self.assertEqual([l.split(" · ")[3] for l in out.splitlines()], ["p1"])
        out = self.run_cli("search", "needle", "--project", "/y/beta/")[1]
        self.assertEqual([l.split(" · ")[3] for l in out.splitlines()], ["p2"])
        for bad in (["--since", "2026-1-5"], ["--until", "yesterday"], ["--limit", "0"]):
            self.assertEqual(self.run_cli("search", "needle", *bad)[0], 2, bad)

    def test_show_only_parses_matching_sessions(self):
        self.add("aaa111", [("you", "one", "2026-01-01T10:00:00Z")])
        self.add("bbb222", [("you", "two", "2026-01-01T10:00:00Z")])
        fake_codex_rollout(self.home, "ccc333", items=[cx_msg("user", "three")])
        parsed = []
        real_c, real_x = sessions.read_claude, sessions.read_codex_rollout
        sessions.read_claude = lambda p: parsed.append(Path(p).stem) or real_c(p)
        sessions.read_codex_rollout = lambda p: parsed.append("codex") or real_x(p)
        try:
            self.assertEqual(self.run_cli("show", "bbb", "--around", "1")[0], 0)
        finally:
            sessions.read_claude, sessions.read_codex_rollout = real_c, real_x
        self.assertEqual(parsed, ["bbb222"])

    def test_search_reads_history_once(self):
        self.add("a", [("you", "needle", "2026-01-01T10:00:00Z")], cwd="/x/p")
        calls = []
        real = sessions.claude_sessions
        sessions.claude_sessions = lambda *a, **k: calls.append(1) or real(*a, **k)
        try:
            self.assertEqual(self.run_cli("search", "needle")[0], 0)
        finally:
            sessions.claude_sessions = real
        self.assertEqual(len(calls), 1)

    def test_project_key_resolves_symlinks(self):
        real = Path(self.tmp.name) / "Real"
        real.mkdir()
        link = Path(self.tmp.name) / "link"
        link.symlink_to(real)
        self.assertEqual(sessions.project_key(str(link)), sessions.project_key(str(real)))
        self.add("s1", [("you", "needle", "2026-01-01T10:00:00Z")], cwd=str(link))
        self.assertEqual(len(self.search(["needle"], sessions.project_key(str(real)))[0]), 1)

    def test_cli_default_sections(self):
        cwd = os.getcwd()
        self.add("here", [("you", "needle", "2026-01-01T10:00:00Z")], cwd=cwd)
        self.add("away", [("you", "needle", "2026-01-02T10:00:00Z")], cwd="/elsewhere/x")
        code, out, _ = self.run_cli("search", "needle")
        lines = out.splitlines()
        self.assertEqual(lines[0], "== this project ==")
        self.assertIn(" · here · you #1 · ", lines[1])
        self.assertEqual(lines[2], "== other projects ==")
        self.assertIn(" · away · you #1 · ", lines[3])


if __name__ == "__main__":
    unittest.main()
