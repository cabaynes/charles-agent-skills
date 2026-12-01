"""lookback: read past Claude Code (and Codex) conversations. Standard library only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

try:
    from compression import zstd  # Python 3.14+; None elsewhere (tests patch this)
except ImportError:
    zstd = None

Session = dict
Msg = dict

CLAUDE_SKIP_PREFIXES = ("<command-", "<local-command-", "<bash-", "<system-reminder>",
                        "<task-notification>", "[Request interrupted")


def warn_unreadable(tool: str, path: Path) -> None:
    print("lookback: couldn't read %s history at %s (format changed?)" % (tool, path),
          file=sys.stderr)


# ---- cache ----

def root_cache_dir(base: Path | None, tool: str, root: Path) -> Path | None:
    """<base>/<tool>-<first 8 hex of sha1(root)>, created with mode 700; None if unusable."""
    if base is None:
        return None
    try:
        folder = Path(base) / ("%s-%s" % (tool, hashlib.sha1(str(root).encode()).hexdigest()[:8]))
        Path(base).mkdir(mode=0o700, parents=True, exist_ok=True)
        folder.mkdir(mode=0o700, exist_ok=True)
        return folder
    except OSError:
        return None


def _load_cache(path: Path) -> Session:
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    session = json.loads(lines[0])
    session["msgs"] = [json.loads(line) for line in lines[1:]]
    return session


def _store_cache(path: Path, session: Session) -> None:
    head = {k: v for k, v in session.items() if k != "msgs"}
    body = "\n".join([json.dumps(head)] + [json.dumps(m) for m in session["msgs"]]) + "\n"
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def cached(key: str, src_mtime: float, build: Callable[[], Session],
           cache_dir: Path | None) -> Session:
    """Return the session stored at <cache_dir>/<key>.jsonl, rebuilding if the source is newer.
    Any cache problem silently falls back to build()."""
    if cache_dir is None:
        return build()
    path = Path(cache_dir) / (key + ".jsonl")
    try:
        # Cache mtime is stamped with the source mtime seen before build(), so a source
        # appended after that is newer than the cache and gets rebuilt. 1e-6 absorbs
        # float rounding in utime.
        if path.stat().st_mtime >= src_mtime - 1e-6:
            return _load_cache(path)
    except (OSError, ValueError, IndexError):
        pass
    session = build()
    try:
        _store_cache(path, session)
        os.utime(path, (src_mtime, src_mtime))
    except OSError:
        pass
    return session


# ---- Claude ----

def _claude_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text"
                         and isinstance(b.get("text"), str))
    return ""


def read_claude(path: Path) -> Session:
    """Parse one Claude session .jsonl into a Session. Bad lines are skipped."""
    session = {"tool": "claude", "id": Path(path).stem, "cwd": "", "scripted": False,
               "archived": False, "msgs": []}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if not isinstance(rec, dict):
                continue
            if not session["cwd"] and isinstance(rec.get("cwd"), str):
                session["cwd"] = rec["cwd"]
            if rec.get("entrypoint") == "sdk-cli":
                session["scripted"] = True
            kind = rec.get("type")
            if kind not in ("user", "assistant") or rec.get("isSidechain") or rec.get("isMeta"):
                continue
            message = rec.get("message")
            text = _claude_text(message.get("content") if isinstance(message, dict) else None)
            if not text.strip():
                continue
            if kind == "user" and text.lstrip().startswith(CLAUDE_SKIP_PREFIXES):
                continue
            if rec.get("isCompactSummary"):
                who = "summary"
            else:
                who = "you" if kind == "user" else "agent"
            session["msgs"].append({"n": len(session["msgs"]) + 1,
                                    "ts": rec.get("timestamp", ""), "who": who, "text": text})
    return session


def claude_sessions(root: Path, cache_dir: Path | None) -> Iterator[Session]:
    """Yield every top-level session under root/<project>/*.jsonl (never subagents/)."""
    root = Path(root)
    if not root.exists():
        return
    try:
        files = sorted(p for d in root.iterdir() if d.is_dir() for p in d.glob("*.jsonl"))
    except OSError:
        warn_unreadable("claude", root)
        return
    folder = root_cache_dir(cache_dir, "claude", root)
    for path in files:
        try:
            yield cached(path.stem, path.stat().st_mtime, lambda p=path: read_claude(p), folder)
        except OSError:
            continue


# ---- Codex ----

CODEX_SKIP_PREFIXES = ("<", "# AGENTS.md instructions")
_ROLLOUT_ID = re.compile(r"^rollout-\d{4}-\d\d-\d\dT\d\d-\d\d-\d\d-(.+?)\.jsonl(\.zst)?$")


def _rollout_id(path: Path) -> str:
    m = _ROLLOUT_ID.match(Path(path).name)
    return m.group(1) if m else Path(path).name.split(".")[0]


def _codex_files(home: Path) -> list:
    out = []
    for folder in ("sessions", "archived_sessions"):
        base = Path(home) / folder
        if base.is_dir():
            out.extend(base.glob("**/rollout-*.jsonl"))
            out.extend(base.glob("**/rollout-*.jsonl.zst"))
    return sorted(out)


def _open_rollout(path: Path):
    if str(path).endswith(".zst"):
        if zstd is None:
            raise OSError("compression.zstd is not available")
        return zstd.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")


def _codex_msg(session: Session, ts: str, who: str, text: str) -> None:
    if not text.strip():
        return
    session["msgs"].append({"n": len(session["msgs"]) + 1, "ts": ts, "who": who, "text": text})


def _parts_text(parts, kinds, user=False) -> str:
    """Join the text parts; for user messages drop each injected-context part first."""
    if not isinstance(parts, list):
        return ""
    texts = [p["text"] for p in parts if isinstance(p, dict)
             and p.get("type") in kinds and isinstance(p.get("text"), str)]
    if user:
        texts = [t for t in texts if not t.lstrip().startswith(CODEX_SKIP_PREFIXES)]
    return "\n".join(texts)


def read_codex_rollout(path: Path) -> Session:
    """Parse one Codex rollout (.jsonl or .jsonl.zst). Bad lines are skipped.
    Raises OSError (or a decompression error) if the file can't be read."""
    session = {"tool": "codex", "id": _rollout_id(path), "cwd": "", "scripted": False,
               "archived": False, "msgs": []}
    with _open_rollout(path) as f:
        for line in f:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            payload = rec.get("payload") if isinstance(rec, dict) else None
            if not isinstance(payload, dict):
                continue
            ts = rec.get("timestamp", "")
            kind = rec.get("type")
            if kind == "session_meta":
                if isinstance(payload.get("id"), str):
                    session["id"] = payload["id"]
                if isinstance(payload.get("cwd"), str):
                    session["cwd"] = payload["cwd"]
                session["scripted"] = payload.get("source") == "exec"
            elif kind == "response_item" and payload.get("type") == "message":
                role = payload.get("role")
                if role == "user":
                    _codex_msg(session, ts, "you", _parts_text(payload.get("content"), ("input_text",), user=True))
                elif role == "assistant":
                    _codex_msg(session, ts, "agent",
                               _parts_text(payload.get("content"), ("output_text",)))
            elif kind == "compacted" and isinstance(payload.get("message"), str):
                _codex_msg(session, ts, "summary", payload["message"])
    return session


def _ro_connect(path: Path):
    """Read-only connection (never immutable=1, so WAL data is seen); None if the file is absent."""
    if not Path(path).exists():
        return None
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True)


def _codex_threads(home: Path):
    """{id: (cwd, source, archived)} from state_5.sqlite; None if absent; raises sqlite3.Error."""
    conn = _ro_connect(Path(home) / "state_5.sqlite")
    if conn is None:
        return None
    with closing(conn):
        return {r[0]: (r[1], r[2], bool(r[3]))
                for r in conn.execute("SELECT id, cwd, source, archived FROM threads")}


def _iso_ms(ms) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(timespec="milliseconds") \
        .replace("+00:00", "Z")


_LOAD = object()


def read_codex_db_thread(home: Path, thread_id: str, info=_LOAD) -> Session:
    """Build a Session from thread_history_1.sqlite. Raises sqlite3.Error if unreadable."""
    session = {"tool": "codex", "id": thread_id, "cwd": "", "scripted": False,
               "archived": False, "msgs": []}
    if info is _LOAD:  # callers that already loaded `threads` pass the row (or None)
        try:
            info = (_codex_threads(home) or {}).get(thread_id)
        except sqlite3.Error:
            info = None
    if info:
        session["cwd"], session["scripted"], session["archived"] = \
            info[0], info[1] == "exec", info[2]
    conn = _ro_connect(Path(home) / "thread_history_1.sqlite")
    if conn is None:
        raise sqlite3.OperationalError("thread_history_1.sqlite not found")
    with closing(conn):
        rows = conn.execute("SELECT created_at_ms, item_json FROM thread_items "
                            "WHERE thread_id = ? ORDER BY rollout_ordinal, created_at_ms",
                            (thread_id,)).fetchall()
    for ms, raw in rows:
        try:
            item = json.loads(raw)
            ts = _iso_ms(ms)
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        kind = item.get("type") if isinstance(item, dict) else None
        if kind == "userMessage":
            _codex_msg(session, ts, "you", _parts_text(item.get("content"), ("text", "input_text"), user=True))
        elif kind == "agentMessage" and isinstance(item.get("text"), str):
            _codex_msg(session, ts, "agent", item["text"])
        elif kind == "contextCompaction":
            _codex_msg(session, ts, "summary", item["text"] if isinstance(item.get("text"), str) else "")
    return session


def codex_sessions(home: Path, cache_dir: Path | None) -> Iterator[Session]:
    """Yield one Session per Codex thread: from its rollout file when readable, else the database."""
    home = Path(home)
    if not home.is_dir():
        return
    folder = root_cache_dir(cache_dir, "codex", home)
    found = {}      # thread id -> Session built from a file
    skipped = set()  # thread ids whose file couldn't be read
    for path in _codex_files(home):
        tid = _rollout_id(path)
        try:
            session = cached(tid, path.stat().st_mtime, lambda p=path: read_codex_rollout(p), folder)
        except Exception:  # unreadable file, no zstd, corrupt archive
            skipped.add(tid)
            continue
        found.setdefault(session["id"], session)
    threads = None
    state_failed = history_failed = False
    try:
        threads = _codex_threads(home)
    except sqlite3.Error:
        state_failed = True
    for tid, session in found.items():
        if threads and tid in threads:
            session["archived"] = threads[tid][2]
    wanted = [t for t in sorted(skipped) if t not in found]
    wanted += [t for t in sorted(threads or {}) if t not in found and t not in skipped]
    for session in found.values():
        yield session
    if not found and not wanted and not skipped:
        # nothing readable at all: the database is all there could be
        if state_failed:
            warn_unreadable("codex", home)
        return
    for tid in wanted:
        try:
            session = read_codex_db_thread(home, tid, (threads or {}).get(tid))
        except sqlite3.Error:
            history_failed = True
            continue
        yield session
    if history_failed:
        warn_unreadable("codex", home)
