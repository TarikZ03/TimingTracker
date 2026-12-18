# TimeTracker

Minimal terminal time tracker. Log hours per project, organised like folders (`thesis/writing/ch1`).

## Setup

```bash
conda create -n tt python=3.13
conda run -n tt pip install textual
echo "alias timing='~/miniconda3/envs/tt/bin/python $PWD/tt.py'" >> ~/.zshrc
```

## Commands

```bash
timing                  # open the interface
timing thesis/writing   # start timing a project (stops the running one, creates the project if new)
timing stop             # stop and save the session
```

## Interface keys

| Key | Action |
|-----|--------|
| `s` | start / stop the highlighted project |
| `n` | new project (`a/b` creates nested projects) |
| `a` | new subproject under the highlighted one |
| `del` | delete highlighted project or session (asks `y`/`n`) |
| `esc` | leave the name box |
| `q` | quit |

- **Projects**: project tree with total time per project (subprojects included) and every session listed under its project.
- **Daily**: totals per day for the last 7 tracked days, split per project.

The interface and the `timing` command can be used at the same time; the interface picks up changes within a second.

## Data

- `data.json`: all projects, sessions and the running timer. A running timer survives quitting or rebooting.
- `days/YYYY-MM-DD.json`: copy of each day's sessions, rewritten on every save.

Session format:

```json
{"project": "coding", "date": "18122026", "start_time": "17:48", "end_time": "17:50",
 "start_ts": 1797612494.0, "end_ts": 1797612650.8}
```

## Autostart

A crontab `@reboot` entry runs the interface in tmux session `tt`:

```bash
@reboot /usr/bin/tmux new -d -s tt ~/miniconda3/envs/tt/bin/python /path/to/tt.py
```

Open it with `tmux attach -t tt`, leave with `Ctrl+b d`.
