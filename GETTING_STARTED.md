# Getting started with seshpool

## What is seshpool?

seshpool is a small command-line tool for when you have several Claude Code
sessions on the go. It lists every session by a readable title instead of an
id, and you can scroll through the list and press Enter to jump back into one.

Without it, getting back into an older session means knowing its id, which
means asking Claude for it and writing it down somewhere. seshpool does that
bookkeeping for you.

```
 seshpool — 4 sessions

› ● Add dark mode to settings page       weather-app   Dec 17 18:42  just now
  ● Fix flaky login tests                shop-backend  Dec 17 16:40    2h ago
  ● Write API docs for orders endpoint   shop-backend  Dec 17 13:15    5h ago
    Plan database migration              notes-cli     Dec 14 09:30    3d ago

 id: 7f3a91c2-5d4e-4b8a-9c61-2e0f8d3b7a45   ● open now (pid 41237, busy)
 dir: /Users/you/projects/weather-app
 ↑/↓ j/k tab move · enter resume · / filter · q quit
```

Each row shows the session's title, the project folder it belongs to, the
date and time it was last used, and how long ago that was. A `●` means the
session is open in a terminal right now.

## What you need

- **Claude Code** installed, so that `claude` runs in your terminal.
- **macOS or Linux.** Windows isn't supported, because the picker is built on
  `curses`, which Python on Windows doesn't include.
- **Python 3.9 or newer.** seshpool uses only the standard library.
- **pip3**, which comes with Python, or **uv** if you have it. Either works.

## Install

Pick whichever matches your setup.

### With pip3

```sh
pip3 install seshpool
```

If pip3 stops with an **`externally-managed-environment`** error, your Python
(common with Homebrew Python 3.12+ and on Linux) doesn't allow installing
packages system-wide. Use one of these instead:

```sh
# pipx installs command-line tools in their own environment (brew install pipx)
pipx install seshpool

# or install just for your user account
pip3 install --user seshpool
```

If you used `--user` and your shell then says `command not found: seshpool`,
add Python's user scripts folder to your PATH. To find it:
`python3 -m site --user-base`, then add `/bin` to the end of the result.

### With uv

```sh
uv tool install seshpool
```

If your shell then says `command not found: seshpool`, run
`uv tool update-shell` and open a new terminal.

### From source (to work on seshpool itself)

Clone the repository and install it in editable mode (`-e`), so changes you
make to the code take effect immediately, with no reinstall:

```sh
git clone https://github.com/rohan9769/seshpool.git
pip3 install -e ./seshpool
```

Run the tests with `python3 -m pytest` (install pytest first).

### Check it worked

```sh
seshpool --version
```

## Your first run

1. Open a terminal. It can be in any folder.
2. Run `seshpool`.
3. Move to the session you want with `↑`/`↓`.
4. Press **Enter**.

seshpool moves to the folder the session was started in and runs
`claude --resume <session-id>` for you. You're now back in that conversation.

To leave without resuming anything, press `q`.

## Everyday use

| You want to… | Run |
|---|---|
| Pick a session and resume it | `seshpool` |
| See your sessions without opening the picker | `seshpool list` |
| See only sessions from the folder you're in | `seshpool --here` |
| See only sessions open right now | `seshpool --live` |
| Show more (or fewer) sessions | `seshpool -n 100` (`-n 0` shows all) |
| Resume one you already know | `seshpool resume 7f3a91` (the start of the id is enough) |
| See every command and option | `seshpool --help` |

The options also work with `list`, e.g. `seshpool list --live`.

### Keys in the picker

| Key | Action |
|---|---|
| `↑` `↓` / `j` `k` | move up and down |
| `Tab` / `Shift-Tab` | cycle forward and back (wraps around) |
| `g` / `G` | jump to the top / bottom |
| `PgUp` / `PgDn` | move a page at a time |
| `/` | start filtering: type words from the title, project or id, then press Enter. `Esc` clears the filter |
| `Enter` | resume the selected session |
| `q` / `Esc` | quit |

### Resuming a session that's already open

If you pick a session marked `●`, seshpool asks
`Resume here too? [y/N]`. Usually you want to switch to the terminal it's
already running in instead; two windows on the same session get confusing.
Press `y` only if you're sure.

## Getting good titles

Claude Code gives each session a short summary title automatically after your
first few messages, and seshpool shows it. To choose the title yourself, run
`/rename` inside the session:

```
/rename Payment API refactor
```

Your own name always takes priority over the automatic one. A session that has
neither shows your first prompt as its title instead.

## Troubleshooting

**"No Claude Code sessions found."** seshpool reads sessions from
`~/.claude`. If your Claude Code data is somewhere else, point seshpool at it:
`export CLAUDE_CONFIG_DIR=/path/to/your/claude/dir`.

**An old session isn't in the list.** Only the 50 most recent sessions are shown by
default. Run `seshpool -n 0` to see all of them, or press `/` to filter.

**"Couldn't find the `claude` command on your PATH."** Make sure `claude` runs
in a normal terminal first; seshpool starts it the same way.

**"warning: … no longer exists."** The folder the session was started in has
been moved or deleted. seshpool resumes from your current folder instead, but
Claude Code may not find the session from there; move the folder back, or run
`claude --resume` from where it now lives.

## Uninstall

Use the same tool you installed with:

```sh
pip3 uninstall seshpool     # if you used pip3
pipx uninstall seshpool     # if you used pipx
uv tool uninstall seshpool  # if you used uv
```

seshpool never changes your sessions, so removing it leaves nothing behind.

## Learn more

- [README.md](README.md) explains how seshpool finds sessions and titles.
- The code is in `src/seshpool/`: `sessions.py` finds the sessions,
  `picker.py` is the full-screen list, and `cli.py` handles the commands.
