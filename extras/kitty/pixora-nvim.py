"""Kitty watcher. Follow the active pane, preserving each OS window's opacity."""
from os.path import basename

from kitty.fast_data_types import add_timer, background_opacity_of, change_background_opacity, get_options


previous = {}


def sync(boss, window, *, finished=False):
    wid = window.os_window_id
    manager = boss.os_window_map.get(wid)
    if not manager or manager.active_window is not window or not get_options().dynamic_background_opacity:
        return
    if not finished and basename(window.get_exe_of_child()) == "nvim":
        if wid not in previous:
            opacity = background_opacity_of(wid)
            if opacity is None:
                return
            previous[wid] = opacity
        change_background_opacity(wid, 1.0)
    elif wid in previous:
        change_background_opacity(wid, previous.pop(wid))


def on_cmd_startstop(boss, window, data):
    if data["is_start"]:
        # Shell integration signals before exec. Check the actual process once
        # after launch, so aliases, $EDITOR and "fg" work without parsing shell input.
        add_timer(lambda _: sync(boss, window), 0.1, False)
    else:
        sync(boss, window, finished=True)


def on_focus_change(boss, window, data):
    if data["focused"]:
        sync(boss, window)


def on_close(boss, window, data):
    if data.get("reason") == "os_window":
        previous.pop(window.os_window_id, None)
    else:
        sync(boss, window, finished=True)
