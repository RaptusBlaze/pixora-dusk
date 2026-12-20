"""Pixora Dusk · underlined Kitty tabs with program icons."""

import re
from os.path import basename, expanduser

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
TOOLS = RUNNERS | PACKAGE_MANAGERS | CONTAINERS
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


def describe(tab, colors):
    live = get_boss().tab_for_id(tab.tab_id)
    window = live.active_window if live else None
    if not window:
        return "", colors.color4, tab.title, False

    info = TabAccessor(tab.tab_id)
    exe = program([info.active_oldest_exe])
    cwd = info.active_oldest_wd
    label = "~" if cwd == HOME else basename(cwd) or cwd or tab.title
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
        if tool in RUNNERS:
            icon, color = "", 0xF5A063
            label = runner_title(tool, commands[tool])
        elif tool in PACKAGE_MANAGERS:
            icon, color = "", 0xFFCAAF
        else:
            icon, color = "", colors.color12
        busy = not window.at_prompt
    elif exe not in SHELLS:
        if exe in {"git", "lazygit", "tig", "gitui"}:
            icon, color = "", colors.color3
        busy = exe not in {"lazygit", "tig", "gitui", "yazi", "tmux"} and not window.at_prompt

    label = live.name or window.override_title or label
    return icon, color, "".join(c for c in label if c.isprintable()), busy


def draw_tab(draw_data, screen, tab, before, max_tab_length, index, is_last, extra_data):
    colors = get_options()
    # Kitty measures a tab several times in one layout pass.
    cache = vars(extra_data).setdefault("dusk_labels", {})
    if tab.tab_id not in cache:
        cache[tab.tab_id] = describe(tab, colors)
    icon, color, label, busy = cache[tab.tab_id]
    notice = tab.needs_attention
    mark = ""
    if notice:
        mark = " " + (draw_data.bell_on_tab.strip() or "!")
    elif tab.num_of_windows_with_progress:
        mark = " " + (TabAccessor(tab.tab_id).progress_percent.strip() or "●")
    elif busy:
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
        cur.fg = as_rgb(int(colors.color1 if notice else colors.color6))
        screen.draw(mark)
    cur.decoration = cur.decoration_fg = 0
    screen.draw(pad)
    end = cur.x
    if separator:
        cur.fg = as_rgb(int(colors.color0))
        screen.draw("│")
    return end
