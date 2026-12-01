"""lookback: read past Claude Code (and Codex) conversations. Standard library only."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Callable, Iterator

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
