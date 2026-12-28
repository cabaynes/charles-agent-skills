"""Unit tests for name_session.py. Run: python3 -m unittest test_name_session"""

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).with_name("name_session.py")
SID = "11111111-2222-3333-4444-555555555555"


def user(text, cwd):
    return {"type": "user", "cwd": cwd, "message": {"role": "user", "content": text}}


def named(title):
    return {"type": "custom-title", "customTitle": title, "sessionId": SID}


def command(name, args="", kind="user", cwd=None):
    body = f"<command-name>/{name}</command-name>\n<command-message>{name}</command-message>\n<command-args>{args}</command-args>"
    return user(body, cwd) if kind == "user" else {"type": "system", "cwd": cwd, "content": body}


class NameSession(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name).resolve()
        self.work = self.root / "my.app"
        self.work.mkdir()
        self.cwd = str(self.work)
        self.config = self.root / "config"
        slug = "".join(c if c.isascii() and c.isalnum() else "-" for c in self.cwd)
        self.transcript = self.config / "projects" / slug / f"{SID}.jsonl"
        self.transcript.parent.mkdir(parents=True)
        self.calls = self.root / "calls.json"
        self.exe = self.root / "claude"
        self.fake("Session renamed to: x")

    def fake(self, reply):
        self.exe.write_text(f"#!{sys.executable}\nimport json,os,sys\n"
                            f"json.dump([sys.argv[1:], os.getcwd(), 'CLAUDECODE' in os.environ], open({str(self.calls)!r}, 'w'))\n"
                            f"print({reply!r})\n")
        self.exe.chmod(0o755)

    def run_it(self, title, *records, **env):
        self.transcript.write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in records))
        full = {"PATH": os.environ["PATH"], "HOME": str(self.root), "CLAUDE_CONFIG_DIR": str(self.config),
                "CLAUDE_CODE_SESSION_ID": SID, "CLAUDE_CODE_EXECPATH": str(self.exe), "CLAUDECODE": "1", **env}
        out = subprocess.run([sys.executable, str(SCRIPT), title], env=full, capture_output=True, text=True)
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        return out.stdout.strip()

    def test_names_an_unnamed_session(self):
        self.assertEqual(self.run_it("Tax bug", command("pickup", cwd=self.cwd)), 'session name: "Tax bug"')
        args, cwd, nested = json.loads(self.calls.read_text())
        self.assertEqual(args[-3:], ["--resume", SID, "/rename Tax bug"])
        self.assertEqual((cwd, nested), (self.cwd, False))

    def test_keeps_a_name_the_user_typed(self):
        out = self.run_it("Tax bug", user("hi", self.cwd), named("Mine"), command("rename", "Mine", "system", self.cwd))
        self.assertEqual(out, 'session name: kept your name "Mine"')
        self.assertFalse(self.calls.exists())

    def test_keeps_a_name_given_at_launch(self):
        self.assertIn("kept", self.run_it("Tax bug", named("Mine"), user("hi", self.cwd)))

    def test_replaces_a_name_carried_over_by_clear(self):
        self.assertEqual(self.run_it("Tax bug", named("Old"), command("clear", cwd=self.cwd), user("hi", self.cwd)),
                         'session name: "Tax bug"')

    def test_keeps_a_carried_name_typed_again(self):
        self.assertIn("kept", self.run_it("Tax bug", named("Old"), command("clear", cwd=self.cwd),
                                          named("Old"), command("rename", "Old", "system", self.cwd)))

    def test_replaces_its_own_earlier_name(self):
        self.run_it("First", command("pickup", cwd=self.cwd))
        self.assertEqual(self.run_it("Second", command("pickup", cwd=self.cwd), named("First")),
                         'session name: "Second"')

    def test_same_name_is_left_alone(self):
        self.assertIn("already", self.run_it("Tax bug", user("hi", self.cwd), named("Tax bug")))
        self.assertFalse(self.calls.exists())

    def test_ignores_folders_the_session_moved_to(self):
        self.run_it("Tax bug", user("a", "/somewhere/else"), user("b", self.cwd))
        self.assertEqual(json.loads(self.calls.read_text())[1], self.cwd)

    def test_failure_hands_back_the_command(self):
        self.fake("something else")
        self.assertIn("type: /rename Tax bug", self.run_it("Tax bug", user("hi", self.cwd)))
        self.assertIn("type: /rename Tax bug", self.run_it("Tax bug", user("hi", self.cwd), CLAUDE_CODE_SESSION_ID=""))

    def test_title_is_one_short_line(self):
        out = self.run_it("/a\n b " + "word " * 40, user("hi", self.cwd))
        self.assertTrue(out.startswith('session name: "a b word'))
        self.assertLessEqual(len(out), 100)


if __name__ == "__main__":
    unittest.main()
