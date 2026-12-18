"""Full-screen curses picker for choosing a session."""

from __future__ import annotations

import curses
from typing import List, Optional

from seshpool.sessions import Session, ago, when

HELP = "↑/↓ j/k tab move · enter resume · / filter · q quit"


def _matches(s: Session, query: str) -> bool:
    hay = f"{s.title} {s.project} {s.id}".lower()
    return all(word in hay for word in query.lower().split())


def pick(sessions: List[Session]) -> Optional[Session]:
    return curses.wrapper(_run, sessions)


def _run(scr, sessions: List[Session]) -> Optional[Session]:
    curses.curs_set(0)
    curses.use_default_colors()
    has_color = curses.has_colors()
    if has_color:
        curses.init_pair(1, curses.COLOR_GREEN, -1)  # live marker
        curses.init_pair(2, curses.COLOR_CYAN, -1)  # project
        curses.init_pair(3, curses.COLOR_YELLOW, -1)  # warnings
    green = curses.color_pair(1) if has_color else curses.A_BOLD
    cyan = curses.color_pair(2) if has_color else 0
    yellow = curses.color_pair(3) | curses.A_BOLD if has_color else curses.A_BOLD
    dim = curses.A_DIM

    query = ""
    filtering = False
    pos = 0
    top = 0
    confirm: Optional[Session] = None

    while True:
        shown = [s for s in sessions if _matches(s, query)] if query else sessions
        pos = max(0, min(pos, len(shown) - 1))
        h, w = scr.getmaxyx()
        list_h = max(1, h - 6)
        if pos < top:
            top = pos
        elif pos >= top + list_h:
            top = pos - list_h + 1

        scr.erase()
        header = f" seshpool — {len(shown)} session{'s' if len(shown) != 1 else ''}"
        if query or filtering:
            header += f"   filter: {query}{'█' if filtering else ''}"
        _put(scr, 0, 0, header, w, curses.A_BOLD)

        proj_w = min(22, max((len(s.project) for s in shown), default=8))
        age_w = 9
        date_w = 12
        title_w = max(10, w - proj_w - date_w - age_w - 9)
        for row, s in enumerate(shown[top : top + list_h]):
            idx = top + row
            y = row + 2
            sel = idx == pos
            base = curses.A_REVERSE if sel else 0
            if sel:
                _put(scr, y, 0, " " * (w - 1), w, base)
            _put(scr, y, 0, "›" if sel else " ", w, base | curses.A_BOLD)
            _put(scr, y, 2, "●" if s.is_live else " ", w, base | green)
            _put(scr, y, 4, s.title.ljust(title_w)[:title_w], w, base)
            x = 4 + title_w + 1
            _put(scr, y, x, s.project[:proj_w].ljust(proj_w), w, base | cyan)
            x += proj_w + 1
            _put(scr, y, x, when(s.modified).ljust(date_w), w, base)
            _put(scr, y, x + date_w + 1, ago(s.modified).rjust(age_w), w, base | dim)

        if not shown:
            _put(scr, 2, 4, "no sessions match", w, dim)

        foot = h - 3
        if shown:
            cur = shown[pos]
            line1 = f" id: {cur.id}"
            if cur.is_live:
                line1 += f"   ● open now (pid {cur.live_pid}, {cur.live_status or 'running'})"
            _put(scr, foot, 0, line1, w, dim)
            _put(scr, foot + 1, 0, f" dir: {cur.cwd or '(unknown)'}", w, dim)
        if confirm:
            _put(
                scr, h - 1, 0,
                f" Already open in another terminal (pid {confirm.live_pid}). Resume here too? [y/N]",
                w, yellow,
            )
        else:
            _put(scr, h - 1, 0, " " + ("type to filter · enter done · esc clear" if filtering else HELP), w, dim)
        scr.refresh()

        key = scr.get_wch()

        if confirm:
            if key in ("y", "Y"):
                return confirm
            confirm = None
            continue

        if filtering:
            if key in ("\n", "\r", curses.KEY_ENTER):
                filtering = False
            elif key == "\x1b":
                query, filtering = "", False
            elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
                query = query[:-1]
            elif key in (curses.KEY_UP, curses.KEY_DOWN):
                pos += -1 if key == curses.KEY_UP else 1
            elif isinstance(key, str) and key.isprintable():
                query += key
                pos = 0
            continue

        if key in ("q", "\x1b", "\x03"):
            return None
        if key in (curses.KEY_UP, "k"):
            pos -= 1
        elif key in (curses.KEY_DOWN, "j"):
            pos += 1
        elif key == "\t":
            pos = (pos + 1) % len(shown) if shown else 0
        elif key == curses.KEY_BTAB:
            pos = (pos - 1) % len(shown) if shown else 0
        elif key in (curses.KEY_HOME, "g"):
            pos = 0
        elif key in (curses.KEY_END, "G"):
            pos = len(shown) - 1
        elif key == curses.KEY_PPAGE:
            pos -= list_h
        elif key == curses.KEY_NPAGE:
            pos += list_h
        elif key == "/":
            filtering = True
        elif key in ("\n", "\r", curses.KEY_ENTER) and shown:
            chosen = shown[pos]
            if chosen.is_live:
                confirm = chosen
            else:
                return chosen


def _put(scr, y: int, x: int, text: str, w: int, attr: int = 0) -> None:
    if x >= w - 1:
        return
    try:
        scr.addnstr(y, x, text, w - 1 - x, attr)
    except curses.error:
        pass
