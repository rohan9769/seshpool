import json
import os
from pathlib import Path

from seshpool.sessions import discover, parse_transcript


def write_jsonl(path: Path, records) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, separators=(",", ":")) for r in records) + "\n")
    return path


def user(text, cwd="/work/app", **extra):
    return {"type": "user", "cwd": cwd, "message": {"role": "user", "content": text}, **extra}


def test_custom_title_beats_ai_title(tmp_path):
    f = write_jsonl(tmp_path / "s1.jsonl", [
        user("build me a thing"),
        {"type": "ai-title", "aiTitle": "Old AI title"},
        {"type": "custom-title", "customTitle": "My rename"},
        {"type": "ai-title", "aiTitle": "Newer AI title"},
    ])
    s = parse_transcript(f)
    assert s.title == "My rename" and s.title_source == "custom"
    assert s.cwd == "/work/app" and s.project == "app"


def test_latest_ai_title_wins(tmp_path):
    f = write_jsonl(tmp_path / "s2.jsonl", [
        user("hi"),
        {"type": "ai-title", "aiTitle": "First"},
        {"type": "ai-title", "aiTitle": "Second"},
    ])
    assert parse_transcript(f).title == "Second"


def test_falls_back_to_first_real_prompt(tmp_path):
    f = write_jsonl(tmp_path / "s3.jsonl", [
        user("<command-name>/clear</command-name>"),
        user([{"type": "tool_result", "content": "x"}]),
        user([{"type": "text", "text": "fix   the\nlogin bug"}]),
    ])
    s = parse_transcript(f)
    assert s.title == "fix the login bug" and s.title_source == "prompt"


def test_empty_session_is_skipped(tmp_path):
    f = write_jsonl(tmp_path / "s4.jsonl", [{"type": "mode", "mode": "normal"}])
    assert parse_transcript(f) is None


def test_discover_orders_filters_and_marks_live(tmp_path):
    home = tmp_path / "claude"
    old = write_jsonl(home / "projects" / "-a" / "old.jsonl", [user("old one", cwd=str(tmp_path))])
    new = write_jsonl(home / "projects" / "-b" / "new.jsonl", [user("new one", cwd="/elsewhere")])
    os.utime(old, (1000, 1000))
    os.utime(new, (2000, 2000))
    (home / "sessions").mkdir()
    (home / "sessions" / "1.json").write_text(json.dumps({"pid": os.getpid(), "sessionId": "new", "status": "idle"}))

    sessions = discover(home=home)
    assert [s.id for s in sessions] == ["new", "old"]
    assert sessions[0].is_live and not sessions[1].is_live

    here = discover(home=home, cwd=str(tmp_path))
    assert [s.id for s in here] == ["old"]


def test_when_shows_time_this_year_and_year_otherwise():
    import time
    from seshpool.sessions import when
    now = time.mktime((2026, 12, 17, 12, 0, 0, 0, 0, -1))
    this_year = time.mktime((2026, 3, 5, 9, 7, 0, 0, 0, -1))
    last_year = time.mktime((2025, 11, 30, 23, 59, 0, 0, 0, -1))
    assert when(this_year, now) == "Mar 05 09:07"
    assert when(last_year, now) == "Nov 30  2025"
