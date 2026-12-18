"""Discover Claude Code sessions from the transcripts under ~/.claude.

Claude Code stores one JSONL transcript per session at
``~/.claude/projects/<encoded-cwd>/<session-id>.jsonl``. Besides the
conversation itself, the transcript carries title records:

* ``custom-title``  - set when you run ``/rename``
* ``ai-title``      - a short summary Claude Code generates automatically
* ``last-prompt``   - the most recent prompt you typed

Sessions open right now are registered at ``~/.claude/sessions/<pid>.json``.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

TITLE_MAX = 120


def claude_home() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


@dataclass
class Session:
    id: str
    title: str
    cwd: Optional[str]
    modified: float
    path: Path
    title_source: str = "none"  # custom | ai | prompt | none
    live_pid: Optional[int] = None
    live_status: Optional[str] = None

    @property
    def project(self) -> str:
        if self.cwd:
            return Path(self.cwd).name or self.cwd
        return self.path.parent.name

    @property
    def is_live(self) -> bool:
        return self.live_pid is not None


def ago(ts: float, now: Optional[float] = None) -> str:
    secs = max(0, int((now or time.time()) - ts))
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if secs >= size:
            return f"{secs // size}{unit} ago"
    return "just now"


def when(ts: float, now: Optional[float] = None) -> str:
    """Local date and time, e.g. 'Dec 17 18:51'; the year replaces the time for older years."""
    t = time.localtime(ts)
    if t.tm_year == time.localtime(now or time.time()).tm_year:
        return time.strftime("%b %d %H:%M", t)
    return time.strftime("%b %d  %Y", t)


def _clean(text: str) -> str:
    text = " ".join(text.split())
    if len(text) > TITLE_MAX:
        text = text[: TITLE_MAX - 1].rstrip() + "…"
    return text


def _prompt_text(message: dict) -> Optional[str]:
    """Return the text a human typed, or None for tool results / system noise."""
    content = message.get("content")
    if isinstance(content, list):
        parts = [
            c.get("text", "")
            for c in content
            if isinstance(c, dict) and c.get("type") == "text"
        ]
        if not parts:
            return None
        content = " ".join(parts)
    if not isinstance(content, str):
        return None
    text = content.strip()
    # Slash-command wrappers, hook output, interrupts etc. start with a tag.
    if not text or text.startswith("<") or text.startswith("[Request interrupted"):
        return None
    return text


def parse_transcript(path: Path) -> Optional[Session]:
    """Read one transcript. Returns None if it holds no real conversation."""
    custom = ai = last_prompt = first_prompt = None
    cwd = None
    try:
        fh = path.open("r", encoding="utf-8", errors="replace")
    except OSError:
        return None
    with fh:
        for line in fh:
            # Cheap substring checks first: transcripts can be large and we
            # only care about a handful of record types.
            if '"type":"custom-title"' in line:
                rec = _loads(line)
                if rec and rec.get("customTitle"):
                    custom = rec["customTitle"]
            elif '"type":"ai-title"' in line:
                rec = _loads(line)
                if rec and rec.get("aiTitle"):
                    ai = rec["aiTitle"]
            elif '"type":"last-prompt"' in line:
                rec = _loads(line)
                if rec and rec.get("lastPrompt"):
                    last_prompt = rec["lastPrompt"]
            elif (cwd is None or first_prompt is None) and '"type":"user"' in line:
                rec = _loads(line)
                if not rec or rec.get("type") != "user" or rec.get("isSidechain"):
                    continue
                if cwd is None and rec.get("cwd"):
                    cwd = rec["cwd"]
                if first_prompt is None:
                    first_prompt = _prompt_text(rec.get("message") or {})

    if custom:
        title, source = custom, "custom"
    elif ai:
        title, source = ai, "ai"
    elif first_prompt or last_prompt:
        title, source = (first_prompt or last_prompt), "prompt"
    else:
        return None  # nothing was ever said in this session

    try:
        modified = path.stat().st_mtime
    except OSError:
        modified = 0.0
    return Session(
        id=path.stem,
        title=_clean(title),
        cwd=cwd,
        modified=modified,
        path=path,
        title_source=source,
    )


def _loads(line: str) -> Optional[dict]:
    try:
        rec = json.loads(line)
    except ValueError:
        return None
    return rec if isinstance(rec, dict) else None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    return True


def live_sessions(home: Optional[Path] = None) -> Dict[str, dict]:
    """Map session id -> registry record for Claude Code processes still running."""
    home = home or claude_home()
    found: Dict[str, dict] = {}
    for f in (home / "sessions").glob("*.json"):
        rec = _loads(f.read_text(errors="replace")) if f.is_file() else None
        if not rec:
            continue
        sid, pid = rec.get("sessionId"), rec.get("pid")
        if isinstance(sid, str) and isinstance(pid, int) and _pid_alive(pid):
            found[sid] = rec
    return found


def discover(
    home: Optional[Path] = None,
    cwd: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[Session]:
    """All sessions, most recently active first.

    ``cwd``: only keep sessions started in this directory.
    """
    home = home or claude_home()
    files: Iterable[Path] = (home / "projects").glob("*/*.jsonl")
    files = sorted(files, key=_mtime, reverse=True)
    live = live_sessions(home)
    want_cwd = os.path.realpath(cwd) if cwd else None

    out: List[Session] = []
    for f in files:
        s = parse_transcript(f)
        if s is None:
            continue
        if want_cwd and (not s.cwd or os.path.realpath(s.cwd) != want_cwd):
            continue
        rec = live.get(s.id)
        if rec:
            s.live_pid = rec.get("pid")
            s.live_status = rec.get("status")
            s.cwd = s.cwd or rec.get("cwd")
        out.append(s)
        if limit and len(out) >= limit:
            break
    return out


def _mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0
