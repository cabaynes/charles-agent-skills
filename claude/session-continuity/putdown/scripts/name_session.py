#!/usr/bin/env python3
"""name_session.py "<title>" - name the running Claude Code session, so /resume can tell sessions apart.

Claude Code titles a session from its first message. When that message is /pickup, every session
gets the same kind of title. /pickup and /putdown call this script with the title of the work.

It runs the built-in `/rename` through `claude -p --resume <this session>`, which makes no model call.
A name the user typed in this session is never replaced. It always exits 0 and prints one line:
naming is a nicety and must not stop a pickup or a putdown.
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

MAX_LEN = 80
KEEP = 500  # names remembered in the log
IDENTITY = ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
            "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_MESSAGING_SOCKET")


def config_dir():
    return pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude")


def clean(title):
    title = " ".join(title.split()).lstrip("/ ")
    if len(title) > MAX_LEN:
        title = title[:MAX_LEN].rsplit(" ", 1)[0]
    return title


def text_of(record):
    content = (record.get("message") or {}).get("content", record.get("content"))
    return content if isinstance(content, str) else json.dumps(content or "")


def read_session(path):
    """Return (current name or None, carried over by /clear?, folder the session belongs to)."""
    current = first = cwd = None
    carried = False      # a name was on file before the conversation began
    opened_by = None     # the first command or message
    renames = set()      # names typed with /rename in this session
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not any(k in line for k in ('"custom-title"', '"type":"user"', '"type":"system"')):
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            kind = rec.get("type")
            if kind == "custom-title":
                current = rec.get("customTitle") or None
                if first is None:
                    first, carried = current, opened_by is None
            elif kind in ("user", "system"):
                body = text_of(rec)
                folder = rec.get("cwd")
                # `claude --resume` looks a session up by the folder its transcript is filed under
                if folder and cwd is None and re.sub(r"[^A-Za-z0-9]", "-", folder) == path.parent.name:
                    cwd = folder
                if opened_by is None and "<local-command-caveat>" not in body:
                    opened_by = body
                if body.startswith("<command-name>/rename</command-name>"):
                    args = re.search(r"<command-args>(.*?)</command-args>", body, re.S)
                    if args:
                        renames.add(" ".join(args.group(1).split()))
    carried = bool(carried and current == first and current not in renames
                   and "<command-name>/clear</command-name>" in (opened_by or ""))
    return current, carried, cwd


def load_log(path):
    try:
        names = json.loads(path.read_text(encoding="utf-8"))
        return names if isinstance(names, list) else []
    except (OSError, ValueError):
        return []


def rename(session, title, cwd):
    exe = os.environ.get("CLAUDE_CODE_EXECPATH")
    if not (exe and os.access(exe, os.X_OK)):
        exe = shutil.which("claude")
    if not exe:
        return False
    env = {k: v for k, v in os.environ.items() if k not in IDENTITY}
    try:
        out = subprocess.run(
            [exe, "-p", "--settings", '{"disableAllHooks":true}', "--resume", session, "/rename " + title],
            cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return "Session renamed to" in out.stdout


def main(argv):
    title = clean(" ".join(argv))
    if not title:
        return "session name: no title given, nothing changed"
    by_hand = f"session name: not set. To set it, type: /rename {title}"
    session = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not re.fullmatch(r"[0-9A-Za-z-]+", session):
        return by_hand
    found = list((config_dir() / "projects").glob(f"*/{session}.jsonl"))
    if not found:
        return by_hand
    path = max(found, key=lambda p: p.stat().st_mtime)
    current, carried, cwd = read_session(path)
    if current == title:
        return f'session name: already "{title}"'
    log = config_dir() / "putdowns" / ".session-names.json"
    ours = load_log(log)
    if current and current not in ours and not carried:
        return f'session name: kept your name "{current}"'
    if not cwd or not os.path.isdir(cwd) or not rename(session, title, cwd):
        return by_hand
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(json.dumps(([n for n in ours if n != title] + [title])[-KEEP:], ensure_ascii=False),
                       encoding="utf-8")
    except OSError:
        pass
    return f'session name: "{title}"'


if __name__ == "__main__":
    try:
        print(main(sys.argv[1:]))
    except Exception as err:  # never stop a pickup or a putdown
        print(f"session name: not set ({type(err).__name__})")
