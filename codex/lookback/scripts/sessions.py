"""lookback: read past Claude Code (and Codex) conversations. Standard library only."""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import os
import re
import sqlite3
import stat
import subprocess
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

# Injected context, not the user's words. Checked per text block (like Codex), so one injected
# block (e.g. the VS Code extension's <ide_opened_file>) doesn't hide the typed text beside it.
CLAUDE_SKIP_PREFIXES = ("<command-", "<local-command-", "<bash-", "<system-reminder>",
                        "<task-notification>", "[Request interrupted", "<ide_")
# Bump when what the readers store changes, so caches built by an older reader are not reused.
CACHE_VERSION = 1


def _isdir(path) -> bool | None:
    """True/False for a folder/other file; None when absent. Any other OSError (an unreadable
    parent, say) is raised: Path.exists()/is_dir() raise it on Python 3.9-3.11 but return False
    on newer Python, so they can't tell "not there" from "can't look"."""
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except (FileNotFoundError, NotADirectoryError):
        return None


def warn_unreadable(tool: str, path: Path) -> None:
    print("lookback: couldn't read %s history at %s (format changed?)" % (tool, path),
          file=sys.stderr)


# ---- cache ----

def root_cache_dir(base: Path | None, tool: str, root: Path) -> Path | None:
    """<base>/<tool>-v<CACHE_VERSION>-<first 8 hex of sha1(root)>, created with mode 700;
    None if unusable."""
    if base is None:
        return None
    try:
        folder = Path(base) / ("%s-v%d-%s" % (tool, CACHE_VERSION,
                                              hashlib.sha1(str(root).encode()).hexdigest()[:8]))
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

def _claude_text(content, user: bool = False) -> str:
    """The text blocks joined; for the user's messages each injected-context block is dropped."""
    if isinstance(content, str):
        texts = [content]
    elif isinstance(content, list):
        texts = [b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"
                 and isinstance(b.get("text"), str)]
    else:
        return ""
    if user:
        texts = [t for t in texts if not t.lstrip().startswith(CLAUDE_SKIP_PREFIXES)]
    return "\n".join(texts)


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
            text = _claude_text(message.get("content") if isinstance(message, dict) else None,
                                user=kind == "user")
            if not text.strip():
                continue
            if rec.get("isCompactSummary"):
                who = "summary"
            else:
                who = "you" if kind == "user" else "agent"
            session["msgs"].append({"n": len(session["msgs"]) + 1,
                                    "ts": rec.get("timestamp", ""), "who": who, "text": text})
    return session


def claude_sessions(root: Path, cache_dir: Path | None,
                    id_prefix: str = "") -> Iterator[Session]:
    """Yield every top-level session under root/<project>/*.jsonl (never subagents/);
    with id_prefix, only those whose id starts with it (the rest are not parsed)."""
    root = Path(root)
    try:
        if _isdir(root) is None:
            return
        files = sorted(p for d in root.iterdir() if d.is_dir() for p in d.glob("*.jsonl"))
    except OSError:
        warn_unreadable("claude", root)
        return
    folder = root_cache_dir(cache_dir, "claude", root)
    for path in files:
        if not path.stem.startswith(id_prefix):
            continue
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
        if _isdir(base):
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
    try:
        if _isdir(path) is None:
            return None
    except OSError as e:  # e.g. an unreadable CODEX_HOME: report it like a broken database
        raise sqlite3.OperationalError(str(e))
    # as_uri() percent-encodes ?, # and % in the path, which a raw "file:%s" would misread
    return sqlite3.connect(Path(os.path.abspath(path)).as_uri() + "?mode=ro", uri=True)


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


def codex_sessions(home: Path, cache_dir: Path | None, id_prefix: str = "") -> Iterator[Session]:
    """Yield one Session per Codex thread: from its rollout file when readable, else the database.
    With id_prefix, only threads whose id starts with it are parsed."""
    home = Path(home)
    try:
        if not _isdir(home):
            return
    except OSError:
        warn_unreadable("codex", home)
        return
    folder = root_cache_dir(cache_dir, "codex", home)
    found = {}      # thread id -> Session built from a file
    skipped = set()  # thread ids whose file couldn't be read
    try:
        files = _codex_files(home)
    except OSError:  # session folders unreadable: the database may still have the threads
        files = []
    for path in files:
        tid = _rollout_id(path)
        if not tid.startswith(id_prefix):
            continue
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
    wanted += [t for t in sorted(threads or {}) if t not in found and t not in skipped
               and t.startswith(id_prefix)]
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


# ---- search layer ----

# Claude Code worktrees live inside the repo: <repo>/.claude/worktrees/<name>[/...].
_CLAUDE_WORKTREE_TAIL = re.compile(r"/\.claude/worktrees/[^/]+(?:/.*)?$")
EXCERPT_BODY = 216  # plus up to two "…" stays within 220


@functools.lru_cache(maxsize=None)
def _codex_worktree_re(configured: str):
    homes = [r"[^\n]*/\.codex"]
    if configured:
        for h in sorted({configured, os.path.realpath(configured)}):
            if h.rstrip("/"):
                homes.append(re.escape(h.rstrip("/")))
    return re.compile(r"^((?:%s)/worktrees/[^/]+/([^/]+))(?:/.*)?$" % "|".join(homes), re.I)


def _codex_worktree(cwd: str):
    """(worktree folder, project name) when cwd is inside a Codex app worktree,
    $CODEX_HOME/worktrees/<id>/<Project>[/...] (any .../.codex, or the configured CODEX_HOME);
    else None. Case-insensitive, so it also recognizes a lowercased project key."""
    m = _codex_worktree_re(os.environ.get("CODEX_HOME") or "").match(cwd)
    return (m.group(1), m.group(2)) if m else None


@functools.lru_cache(maxsize=None)
def _main_repo(worktree: str) -> str | None:
    """The main checkout a git worktree belongs to (parent of its common .git dir); None when
    the folder is gone or git can't tell. One git call per worktree folder."""
    if not os.path.isdir(worktree):
        return None
    try:
        out = subprocess.run(["git", "-C", worktree, "rev-parse", "--path-format=absolute",
                              "--git-common-dir"], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    common = out.stdout.decode("utf-8", "replace").strip()
    if out.returncode or not os.path.isabs(common):
        return None
    common = common.rstrip("/")
    return os.path.dirname(common) if os.path.basename(common) == ".git" else common


def _project_base(cwd: str) -> str:
    """cwd as a project folder: a Claude worktree becomes its repo; a Codex app worktree its
    main checkout when that can still be found, else the worktree folder itself (whose
    basename is the project name). No trailing /."""
    wt = _codex_worktree(cwd)
    if wt:
        return (_main_repo(wt[0]) or wt[0]).rstrip("/")
    return _CLAUDE_WORKTREE_TAIL.sub("", cwd).rstrip("/")


def _label(cwd: str) -> str:
    """Project name printed on a hit: the folder's basename, or a Codex worktree's <Project>."""
    wt = _codex_worktree(cwd)
    return wt[1] if wt else os.path.basename(_CLAUDE_WORKTREE_TAIL.sub("", cwd).rstrip("/"))


@functools.lru_cache(maxsize=None)
def project_key(cwd: str) -> str:
    """_project_base(cwd) with symlinks resolved (so /tmp and /private/tmp agree), lowercased.
    "" stays ""."""
    base = _project_base(cwd)
    return os.path.realpath(base).lower() if base else ""


def _git_root(cwd: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    root = out.stdout.decode("utf-8", "replace").strip()
    return root if out.returncode == 0 and root else None


def current_key(cwd: str) -> str:
    """project_key of the git root of cwd (cwd itself when it isn't in a repo)."""
    return project_key(_git_root(cwd) or cwd)


def _in_scope(key: str, scope: str) -> bool:
    """scope: "all"; a key (contains "/": the project or anything under it); or a bare name
    (basename of the key)."""
    if scope == "all":
        return True
    name = key.rsplit("/", 1)[-1]
    if "/" in scope:
        if key == scope or key.startswith(scope + "/"):
            return True
        # a Codex worktree whose checkout is gone is known only by its project name
        return bool(_codex_worktree(key)) and name == scope.rstrip("/").rsplit("/", 1)[-1]
    return name == scope.lower()


def _local(ts) -> datetime | None:
    """ISO UTC string (Z or +00:00, any fraction length) -> aware local datetime; None if bad."""
    if not isinstance(ts, str):
        return None
    ts = re.sub(r"\.(\d+)", lambda m: "." + m.group(1).ljust(6, "0")[:6], ts.strip())
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone()


def _date(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


def _running_ids() -> dict:
    """Ids of the session this process runs inside, per tool (always left out)."""
    env = os.environ
    return {"claude": {env.get("CLAUDE_CODE_SESSION_ID")} - {None, ""},
            # a running Codex exposes its thread id in CODEX_THREAD_ID (same value as
            # CODEX_SESSION_ID); verified with `env` inside `codex exec`
            "codex": {env.get("CODEX_THREAD_ID"), env.get("CODEX_SESSION_ID")} - {None, ""}}


def all_sessions(include_scripted: bool, id_prefix: str = "") -> Iterator[Session]:
    """Every Claude and Codex session, minus the running one (and scripted runs by default).
    id_prefix: parse only sessions whose id starts with it.
    History roots come from LOOKBACK_CLAUDE_DIR, CODEX_HOME and LOOKBACK_CACHE_DIR."""
    env = os.environ
    cache = Path(env.get("LOOKBACK_CACHE_DIR") or Path.home() / ".cache" / "lookback")
    claude = Path(env.get("LOOKBACK_CLAUDE_DIR") or Path.home() / ".claude" / "projects")
    codex = Path(env.get("CODEX_HOME") or Path.home() / ".codex")
    running = _running_ids()
    for source in (claude_sessions(claude, cache, id_prefix),
                   codex_sessions(codex, cache, id_prefix)):
        for s in source:
            if s["id"] in running[s["tool"]] or (s["scripted"] and not include_scripted):
                continue
            yield s


def _excerpt(text: str, terms: list) -> str:
    flat = " ".join(text.split())
    low = flat.lower()
    found = [low.find(t) for t in terms] if len(low) == len(flat) else []
    found = [i for i in found if i >= 0]
    at = min(found) if found else 0
    start = max(0, min(at - 80, len(flat) - EXCERPT_BODY))
    end = start + EXCERPT_BODY
    return ("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else "")


def search(terms, scope: str, since, until, limit: int, include_scripted: bool,
           exclude: str | None = None, sessions=None) -> tuple:
    """Messages containing ALL terms (literal, case-insensitive), best first: score (total
    occurrences) desc, then newest. When none has all terms, any-term matches are returned and
    the bool is True. scope: "all", a project key or a bare project name; exclude: a project key
    to leave out (the CLI's "other projects"). since/until: inclusive local YYYY-MM-DD.
    sessions: an already loaded list from all_sessions(True), to avoid re-reading history."""
    terms = [t.lower() for t in terms if t]
    every, anyterm = [], []
    for s in (all_sessions(True) if sessions is None else sessions):
        if s["scripted"] and not include_scripted:
            continue
        key = project_key(s["cwd"])
        if not _in_scope(key, scope) or (exclude and _in_scope(key, exclude)):
            continue
        project = _label(s["cwd"])
        for m in s["msgs"]:
            low = m["text"].lower()
            counts = [low.count(t) for t in terms]
            if not sum(counts):
                continue
            dt = _local(m["ts"])
            if dt is None or (since and _date(dt) < since) or (until and _date(dt) > until):
                continue
            hit = (sum(counts), dt.timestamp(), _date(dt), s["tool"], project, s["id"],
                   m["who"], m["n"], m["text"])
            anyterm.append(hit)
            if all(counts):
                every.append(hit)
    pool = every or anyterm
    pool.sort(key=lambda h: (h[0], h[1]), reverse=True)
    top = [{"date": h[2], "tool": h[3], "project": h[4], "id": h[5], "who": h[6], "n": h[7],
            "excerpt": _excerpt(h[8], terms), "score": h[0]} for h in pool[:limit]]
    return top, not every and bool(anyterm)


class PrefixError(Exception):
    """show: no session, or more than one, matches the id prefix (.ids lists the matches)."""

    def __init__(self, ids):
        super().__init__(ids)
        self.ids = ids


def find_session(prefix: str) -> Session:
    """The one session whose id starts with prefix (scripted sessions included; an exact id
    wins). Raises PrefixError when zero or several sessions match."""
    found = [s for s in all_sessions(True, prefix) if s["id"].startswith(prefix)]
    exact = [s for s in found if s["id"] == prefix]
    found = exact or found
    if len(found) != 1:
        raise PrefixError(sorted(s["id"] for s in found))
    return found[0]


def _window(session: Session, around: int, before: int, after: int) -> list:
    return [m for m in session["msgs"] if around - before <= m["n"] <= around + after]


def show(prefix: str, around: int, before: int, after: int) -> list:
    """Messages around-before..around+after of the session find_session(prefix) picks."""
    return _window(find_session(prefix), around, before, after)


def projects() -> list:
    """[(path, last date)], newest first: every existing project folder seen in non-scripted
    sessions, resolved to its git root (else the folder), deduped, local dates."""
    last = {}  # project folder (worktrees mapped to their checkout) -> newest local date
    for s in all_sessions(False):
        dates = [_date(d) for d in (_local(m["ts"]) for m in s["msgs"]) if d]
        if s["cwd"] and dates:
            cwd = _project_base(s["cwd"])
            last[cwd] = max(last.get(cwd, ""), max(dates))
    best = {}  # project key -> (path, date)
    for cwd in sorted(last):
        if not os.path.isdir(cwd):
            continue
        root = _git_root(cwd) or cwd
        key = project_key(root)
        old = best.get(key)
        best[key] = (root, max(last[cwd], old[1]) if old else last[cwd])
    return sorted(best.values(), key=lambda r: (r[1], r[0]), reverse=True)


def oldest() -> dict:
    """{tool: oldest local message date} over non-scripted sessions; tools with none omitted."""
    out = {}
    for s in all_sessions(False):
        for m in s["msgs"]:
            dt = _local(m["ts"])
            if dt and (s["tool"] not in out or _date(dt) < out[s["tool"]]):
                out[s["tool"]] = _date(dt)
    return out


# ---- CLI ----

SHOW_CAP = 1500


def _day(value: str) -> str:
    try:
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", value):
            raise ValueError
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError("%r is not a YYYY-MM-DD date" % value)
    return value


def _positive(value: str) -> int:
    if not value.isdigit() or int(value) < 1:
        raise argparse.ArgumentTypeError("%r is not a whole number of 1 or more" % value)
    return int(value)


def short_ids(wanted, ids, minimum: int = 8) -> dict:
    """{id: shortest prefix (>= minimum chars) that no other id in `ids` starts with}."""
    ids = set(ids)
    out = {}
    for i in set(wanted):
        n = min(minimum, len(i))
        while n < len(i) and sum(o.startswith(i[:n]) for o in ids) > 1:
            n += 1
        out[i] = i[:n]
    return out


def _print_hits(hits: list, fallback: bool, short: dict) -> None:
    if fallback:
        print("(no message has all terms; showing any-term matches)")
    for h in hits:
        print("%s · %s · %s · %s · %s #%d · %s" % (h["date"], h["tool"], h["project"],
                                                  short[h["id"]], h["who"], h["n"], h["excerpt"]))


def _cmd_search(a) -> int:
    loaded = list(all_sessions(True))  # history is read once per command
    run = lambda scope, **kw: search(a.terms, scope, a.since, a.until, a.limit,
                                     a.include_scripted, sessions=loaded, **kw)
    if a.project is None:
        key = current_key(os.getcwd())
        results = [run(key), run("all", exclude=key)]
    else:
        name = a.project
        results = [run("all" if name.lower() == "all" else
                       project_key(name) if "/" in name else name.lower())]
    # unique among every session `show` can resolve (computed once per run)
    wanted = {h["id"] for hits, _ in results for h in hits}
    short = short_ids(wanted, [s["id"] for s in loaded]) if wanted else {}
    if a.project is None:
        print("== this project ==")
    _print_hits(*results[0], short)
    if a.project is None:
        print("== other projects ==")
        _print_hits(*results[1], short)
    return 0


def _cmd_show(a) -> int:
    try:
        session = find_session(a.prefix)
    except PrefixError as e:
        if e.ids:
            print("lookback: %r matches several sessions: %s" % (a.prefix, ", ".join(e.ids)),
                  file=sys.stderr)
            return 2
        print("lookback: no session id starts with %r" % a.prefix, file=sys.stderr)
        return 1
    msgs = _window(session, a.around, a.before, a.after)
    if not msgs:
        print("lookback: no messages in that range (the session has %d)" % len(session["msgs"]),
              file=sys.stderr)
        return 1
    for m in msgs:
        dt = _local(m["ts"])
        text = m["text"]
        if len(text) > SHOW_CAP:
            text = "%s … (+%d chars)" % (text[:SHOW_CAP], len(text) - SHOW_CAP)
        print("#%d · %s · %s\n%s\n" % (m["n"], m["who"],
                                        dt.strftime("%Y-%m-%d %H:%M") if dt else m["ts"], text))
    return 0


def _cmd_projects(a) -> int:
    """One line per project, newest first: "<last local date>  <path>"."""
    for path, date in projects():
        print("%s  %s" % (date, path))
    return 0


def _cmd_oldest(a) -> int:
    """One line per tool: "<tool> <oldest local date>"."""
    for tool, date in sorted(oldest().items()):
        print("%s %s" % (tool, date))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="sessions.py",
                                     description="Search past Claude Code and Codex conversations.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search", help="find messages containing all TERMs")
    p.add_argument("terms", nargs="+", metavar="TERM")
    p.add_argument("--project", help="all, or a project folder name (or path)")
    p.add_argument("--since", type=_day, metavar="YYYY-MM-DD")
    p.add_argument("--until", type=_day, metavar="YYYY-MM-DD")
    p.add_argument("--limit", type=_positive, default=10)
    p.add_argument("--include-scripted", action="store_true")
    p.set_defaults(run=_cmd_search)
    p = sub.add_parser("show", help="print messages around message N of a session")
    p.add_argument("prefix", metavar="PREFIX")
    p.add_argument("--around", type=int, required=True, metavar="N")
    p.add_argument("--before", type=int, default=3)
    p.add_argument("--after", type=int, default=3)
    p.set_defaults(run=_cmd_show)
    sub.add_parser("projects", help="list project folders by last use").set_defaults(
        run=_cmd_projects)
    sub.add_parser("oldest", help="oldest message date per tool").set_defaults(run=_cmd_oldest)
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        # a lone surrogate in old history text must not kill printing
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass
    try:
        return args.run(args) or 0
    except BrokenPipeError:  # e.g. piped into head: stop quietly
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
        return 0


if __name__ == "__main__":
    sys.exit(main())
