"""Command-line entry point: ``seshpool``."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from typing import List, Optional

from seshpool import __version__
from seshpool.sessions import Session, ago, discover, when


EPILOG = """\
examples:
  seshpool                  pick a session and resume it
  seshpool --here           pick from sessions started in this folder
  seshpool list --live      show the sessions open right now
  seshpool list -n 0        show every session
  seshpool resume 7f3a91    resume the session whose id starts with 7f3a91

keys in the picker:
  ↑/↓  j/k  tab/shift-tab   move between sessions
  g/G  pgup/pgdn            jump to top/bottom, move a page
  /                         filter by title, project or id (esc clears)
  enter                     resume the selected session
  q  esc                    quit

● marks a session that is open in a terminal right now.
Run `seshpool <command> --help` for help on one command.
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="seshpool",
        description=(
            "Browse your Claude Code sessions by title and resume one.\n"
            "With no command, opens the interactive picker."
        ),
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"seshpool {__version__}")
    add_filters(p, defaults=True)
    sub = p.add_subparsers(dest="command", title="commands", metavar="<command>")
    for name, help_, desc in (
        ("pick", "open the interactive picker (the default)",
         "Open the interactive picker. Enter resumes the selected session."),
        ("list", "print sessions as a table",
         "Print sessions as a table: ● if open now, short id, title, project, "
         "date last used and how long ago."),
    ):
        add_filters(sub.add_parser(name, help=help_, description=desc), defaults=False)
    r = sub.add_parser(
        "resume",
        help="resume a session by id",
        description=(
            "Resume a session by id, without opening the picker. "
            "The first few characters are enough if they match only one session."
        ),
    )
    r.add_argument("id", help="the session id, or the start of it (see `seshpool list`)")
    sub.add_parser("help", help="show this help")
    return p


def add_filters(p: argparse.ArgumentParser, defaults: bool) -> None:
    # Options live on both the main parser and each subcommand, so they work
    # before or after it. Subcommands use SUPPRESS so they don't overwrite a
    # value given before the subcommand with their own default.
    d = (lambda v: v) if defaults else (lambda v: argparse.SUPPRESS)
    p.add_argument(
        "-n", "--limit", type=int, default=d(50), metavar="N",
        help="show at most this many recent sessions (default 50, 0 = all)",
    )
    p.add_argument(
        "--here", action="store_true", default=d(False),
        help="only sessions started in the current directory",
    )
    p.add_argument(
        "--live", action="store_true", default=d(False),
        help="only sessions that are open in a terminal right now",
    )


def load(args) -> List[Session]:
    sessions = discover(
        cwd=os.getcwd() if args.here else None,
        limit=None if args.live else (args.limit or None),
    )
    if args.live:
        sessions = [s for s in sessions if s.is_live][: args.limit or None]
    return sessions


def print_table(sessions: List[Session]) -> None:
    if not sessions:
        print("No Claude Code sessions found.")
        return
    width = shutil.get_terminal_size((120, 20)).columns
    proj_w = min(22, max(len(s.project) for s in sessions))
    title_w = max(20, width - proj_w - 8 - 12 - 10 - 10)
    for s in sessions:
        mark = "●" if s.is_live else " "
        title = s.title if len(s.title) <= title_w else s.title[: title_w - 1] + "…"
        print(
            f"{mark} {s.id[:8]}  {title.ljust(title_w)}  "
            f"{s.project[:proj_w].ljust(proj_w)}  {when(s.modified):<12}  {ago(s.modified):>8}"
        )


def resume(session: Session) -> int:
    claude = shutil.which("claude")
    if not claude:
        print("Couldn't find the `claude` command on your PATH.", file=sys.stderr)
        return 127
    # `claude --resume` looks up sessions per project, so it must run in the
    # directory the session was started in.
    if session.cwd and os.path.isdir(session.cwd):
        os.chdir(session.cwd)
    elif session.cwd:
        print(
            f"warning: {session.cwd} no longer exists; resuming from {os.getcwd()}",
            file=sys.stderr,
        )
    print(f"Resuming “{session.title}” in {os.getcwd()}", file=sys.stderr)
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(claude, [claude, "--resume", session.id])
    return 0  # not reached


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "help":
        parser.print_help()
        return 0

    if args.command == "resume":
        args.limit = 0
        matches = [s for s in load(args) if s.id.startswith(args.id)]
        if len(matches) != 1:
            what = "No session" if not matches else f"{len(matches)} sessions"
            print(f"{what} match id '{args.id}'.", file=sys.stderr)
            return 1
        return resume(matches[0])

    sessions = load(args)

    if args.command == "list" or not (sys.stdin.isatty() and sys.stdout.isatty()):
        print_table(sessions)
        return 0

    if not sessions:
        print("No Claude Code sessions found.")
        return 0
    try:
        from seshpool.picker import pick
    except ImportError:  # no curses, e.g. Python on Windows
        print(
            "The interactive picker needs curses, which this Python doesn't have.\n"
            "Use `seshpool list` and `seshpool resume <id>` instead.",
            file=sys.stderr,
        )
        return 1
    chosen = pick(sessions)
    if chosen is None:
        return 0
    return resume(chosen)
