"""Pixora Dusk · underlined Kitty tabs with program icons."""

import re
import shlex
from collections import Counter
from os.path import basename, expanduser
from typing import NamedTuple

from kittens.ssh.utils import get_connection_data
from kitty.fast_data_types import get_boss, get_options, truncate_point_for_length, wcswidth
from kitty.tab_bar import TabAccessor, as_rgb

HOME = expanduser("~")
SHELLS = {"", "sh", "bash", "zsh", "fish", "nu", "dash", "ksh"}
EDITORS = {"nvim", "vim", "vi", "nvim.appimage"}
PAGERS = {"moor", "less", "more", "most", "ov", "pager", "nvimpager", "bat", "batcat", "delta", "man"}
RUNNERS = {"just", "make", "gmake", "task", "go-task"}
PACKAGE_MANAGERS = {"cargo", "npm", "npx", "pnpm", "yarn", "bun"}
CONTAINERS = {"docker", "docker-compose", "podman", "podman-compose"}
TASKS = RUNNERS | PACKAGE_MANAGERS
TOOLS = TASKS | CONTAINERS
RUNNER_OPTIONS = {
    "just": {"-f", "--justfile", "-d", "--working-directory", "-E", "--dotenv-path",
             "-F", "--dotenv-filename", "--color", "--jobs", "--shell", "--shell-arg"},
    "make": {"-C", "--directory", "-f", "--file", "--makefile", "-I", "--include-dir"},
    "task": {"-d", "--dir", "-t", "--taskfile", "-C", "--concurrency", "-o", "--output"},
}


def runner_title(exe, args):
    """Only show the first target. Never copy a recipe's arguments into a tab."""
    kind = {"go-task": "task", "gmake": "make"}.get(exe, exe)
    remaining = iter(args[1:])
    for arg in remaining:
        if kind == "just" and arg == "--set":
            next(remaining, None)
            next(remaining, None)
        elif arg in RUNNER_OPTIONS[kind]:
            next(remaining, None)
        elif kind == "task" and arg == "--":
            break
        elif kind == "make" and arg in ("-j", "--jobs"):
            continue
        elif kind == "make" and (arg.isdigit() or re.fullmatch(r"-j\d+", arg)):
            continue
        elif arg in ("-q", "-v", "-n", "-s", "--quiet", "--verbose", "--dry-run",
                     "--no-dotenv", "--no-deps", "--silent", "--yes", "--time", "--"):
            continue
        elif "=" in arg:
            continue
        elif re.fullmatch(r"[\w.][\w.:-]*", arg):
            return f"{exe} {arg}"
        else:
            break
    return exe


def program(args):
    # npm rewrites argv[0] to e.g. "npm run build". pnpm may run via Node.
    name = basename(args[0]).lstrip("-")
    if args[0].startswith(("npm ", "npx ")):
        return args[0].partition(" ")[0]
    if name in ("node", "nodejs") and len(args) > 1:
        script = basename(args[1]).split(".", 1)[0].removesuffix("-cli")
        if script in PACKAGE_MANAGERS:
            return script
    return name


def starting_task(window):
    # Zsh can update the title before the runner has joined the foreground
    # process group. Only accept simple commands reported by shell integration.
    if not getattr(window, "last_cmd_output_start_time", 0):
        return None
    command = window.last_cmd_cmdline
    if not command or re.search(r"[\n;&|`$()<>]", command):
        return None
    try:
        args = shlex.split(command)
    except ValueError:
        return None
    if args and program(args) in TASKS:
        return args
    return None


class Label(NamedTuple):
    icon: str
    color: int
    text: str
    busy: bool
    project: str = ""
    result: int | None = None


def task_result(window, active, label, is_task):
    # Shell integration reports the exit code for the whole command. Remember
    # only tasks seen running in this pane, never the command line or arguments.
    started = getattr(window, "last_cmd_output_start_time", 0)
    if started and is_task:
        window._pixora_task = (started, hash(window.last_cmd_cmdline), label)
    elif previous := getattr(window, "_pixora_task", None):
        start, command, running = previous
        if (started and start != started) or command != hash(window.last_cmd_cmdline):
            del window._pixora_task
        elif not started and window.at_prompt:
            if active:
                del window._pixora_task
            else:
                return running._replace(busy=False, result=window.last_cmd_exit_status)
    return label


def describe(tab, colors):
    live = get_boss().tab_for_id(tab.tab_id)
    window = live.active_window if live else None
    if not window:
        return Label("", colors.color4, tab.title, False)

    info = TabAccessor(tab.tab_id)
    exe = program([info.active_oldest_exe])
    cwd = info.active_oldest_wd
    directory = "~" if cwd == HOME else basename(cwd) or cwd or tab.title
    label = directory
    project = ""
    is_task = False
    icon, color = "", colors.color4
    busy = False

    # A runner may start an editor or pager without leaving the foreground group.
    commands = {exe: []}
    if not window.at_prompt:
        for process in sorted(window.child.foreground_processes, key=lambda p: p.get("pid", 0)):
            if args := process.get("cmdline"):
                name = program(args)
                if not commands.get(name):
                    commands[name] = args
    tool = next((name for name in commands if name in TOOLS), None)
    if not tool and commands.keys() <= SHELLS and (args := starting_task(window)):
        tool = program(args)
        commands[tool] = args

    ssh_argv = []
    if exe == "ssh":
        ssh_argv = window.child.foreground_cmdline
    elif exe in {"kitten", "kitty"}:
        ssh_argv = window.ssh_kitten_cmdline()

    if PAGERS.intersection(commands):
        icon, color = "", colors.color6
    elif EDITORS.intersection(commands):
        icon, color = "", colors.color2
    elif ssh_argv:
        icon, color, label = "", colors.color5, "SSH"
        try:
            connection = get_connection_data(ssh_argv, extra_args=("--kitten",))
        except (ValueError, OSError):
            connection = None
        if connection:
            label = connection.hostname.rsplit("@", 1)[-1]
    elif tool:
        is_task = tool in TASKS
        if tool in RUNNERS:
            icon, color = "", 0xF5A063
            label = runner_title(tool, commands[tool])
            project = directory
        elif tool in PACKAGE_MANAGERS:
            icon, color = "", 0xFFCAAF
        else:
            icon, color = "", colors.color12
        busy = not window.at_prompt
    elif exe not in SHELLS:
        if exe in {"git", "lazygit", "tig", "gitui"}:
            icon, color = "", colors.color3
        busy = exe not in {"lazygit", "tig", "gitui", "yazi", "tmux"} and not window.at_prompt

    item = task_result(window, tab.is_active, Label(icon, color, label, busy, project), is_task)
    if title := live.name or window.override_title:
        item = item._replace(text=title, project="")
    return item


def tab_labels(tab, colors):
    # Measure and draw with the same titles, including the first of a pair.
    manager = get_boss().os_window_map.get(tab.os_window_id)
    visible = getattr(manager.tab_bar, "last_laid_out_tabs", ()) if manager else ()
    labels = {other.tab_id: describe(other, colors) for other in visible or (tab,)}
    counts = Counter(item.text for item in labels.values() if item.project)
    for key, item in labels.items():
        text = item.text
        if item.project and counts[text] > 1:
            text = f"{item.project} · {text}"
        if not text.isprintable():
            text = "".join(c for c in text if c.isprintable())
        if text != item.text:
            labels[key] = item._replace(text=text)
    return labels


def draw_tab(draw_data, screen, tab, before, max_tab_length, index, is_last, extra_data):
    colors = get_options()
    # Kitty measures a tab several times in one layout pass.
    if tab.tab_id not in getattr(extra_data, "dusk_labels", ()):
        extra_data.dusk_labels = tab_labels(tab, colors)
    item = extra_data.dusk_labels[tab.tab_id]
    icon, color, label = item.icon, item.color, item.text
    notice = tab.needs_attention
    mark = ""
    mark_color = colors.color6
    if notice:
        mark = " " + (draw_data.bell_on_tab.strip() or "!")
        mark_color = colors.color1
    elif tab.num_of_windows_with_progress:
        mark = " " + (TabAccessor(tab.tab_id).progress_percent.strip() or "●")
    elif item.result is not None:
        mark = " ✗" if item.result else " ✓"
        if item.result:
            mark_color = colors.color1
    elif item.busy:
        mark = " ●"

    width = max(1, max_tab_length)
    separator = not is_last and width >= 4
    # Keep short labels padded, then reclaim space before truncating a title.
    spare = width - int(separator) - wcswidth(icon + " " + label + mark)
    pad = "  " if spare >= 4 else " " if spare >= 2 else ""
    room = width - int(separator) - 2 * len(pad)
    if wcswidth(mark) + 3 > room:
        mark = ""
    prefix = icon + " " if icon and room - wcswidth(mark) >= 3 else ""
    room -= wcswidth(prefix + mark)
    if wcswidth(label) > room:
        label = label[:truncate_point_for_length(label, room - 1)] + "…"

    cur = screen.cursor
    # Classic's active foreground expects a filled tab. Use gold on the flat bar.
    title_color = as_rgb(int(colors.color3) if tab.is_active else draw_data.tab_fg(tab))
    cur.bold = cur.italic = False
    cur.bg = as_rgb(int(draw_data.default_bg))
    screen.draw(pad)
    if tab.is_active:
        cur.decoration = 1
        cur.decoration_fg = title_color
    cur.fg = as_rgb(int(color))
    screen.draw(prefix)
    cur.fg = title_color
    screen.draw(label)
    if mark:
        cur.fg = as_rgb(int(mark_color))
        screen.draw(mark)
    cur.decoration = cur.decoration_fg = 0
    screen.draw(pad)
    end = cur.x
    if separator:
        cur.fg = as_rgb(int(colors.color0))
        screen.draw("│")
    return end
