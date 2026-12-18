# seshpool

Juggling several Claude Code sessions? `seshpool` lists all of them by title,
so you no longer have to ask Claude for the session id and write it down. Run
it, move through the list, and press Enter to resume a session.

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

`●` marks a session that is open in a terminal right now.

New here? Start with the
[getting started guide](https://github.com/rohan9769/seshpool/blob/HEAD/GETTING_STARTED.md).

## Install

```sh
pip3 install seshpool
```

Or with uv or pipx, which keep it in its own environment:

```sh
uv tool install seshpool
pipx install seshpool
```

If pip3 fails with `externally-managed-environment` (Homebrew Python 3.12+,
most Linux distros), use pipx, uv, or `pip3 install --user seshpool`. See the
[getting started guide](https://github.com/rohan9769/seshpool/blob/HEAD/GETTING_STARTED.md#install)
for details.

Requirements: macOS or Linux, Python 3.9 or newer, and Claude Code. seshpool
uses only the standard library. Windows isn't supported: the interactive
picker is built on `curses`, which Python on Windows doesn't include.

### From source

To work on seshpool itself, clone the repository and install it in editable
mode, so your changes take effect without reinstalling:

```sh
git clone https://github.com/rohan9769/seshpool.git
pip3 install -e ./seshpool
```

Run the tests with `python3 -m pytest` (install pytest first).

## Use

| Command | What it does |
|---|---|
| `seshpool` | interactive picker; Enter resumes the session you chose |
| `seshpool list` | print the sessions as a table (also what you get when output is piped) |
| `seshpool resume <id-prefix>` | resume directly, e.g. `seshpool resume 7f3a91` |
| `seshpool --help` | list every command, option and picker key (also `seshpool help`) |
| `--here` | only sessions started in the current directory |
| `--live` | only sessions open right now |
| `-n 20` | how many recent sessions to show (default 50, `0` = all) |

Keys in the picker: `↑/↓`, `j/k` or `Tab`/`Shift-Tab` move between sessions,
`g/G` jump to the top or bottom, `/` filters by title, project or id, `Enter`
resumes, and `q` or `Esc` quits.

## Where the titles come from

Claude Code already titles every session inside its transcript
(`~/.claude/projects/<project>/<session-id>.jsonl`), so seshpool makes no API
calls. For each session it uses, in order:

1. the name you gave it with `/rename`,
2. the summary title Claude Code generated (`ai-title`),
3. the first prompt you typed.

To resume, seshpool changes to the directory the session was started in and
runs `claude --resume <id>` there, because Claude Code looks up sessions by
project directory. If the session is still open in another terminal, it asks
before resuming, since two windows writing to one session would get confusing.

Set `CLAUDE_CONFIG_DIR` if your Claude data lives somewhere other than
`~/.claude`.
