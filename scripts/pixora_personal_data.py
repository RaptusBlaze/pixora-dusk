"""Portable Pixora preferences and opt-in per-user desktop integrations."""
from dataclasses import dataclass
from datetime import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import folder_colors as folders
import pixora_actions as actions
import pixora_theme as theme
import pixora_runtime as runtime
from pixora_packages import component_selection, desktop_exec
from pixora_personal_folder import destination, service_menu, store

SCHEDULE = {"day": "07:00", "night": "19:00", "palette": "PixoraDusk"}
LIMIT = 1024 * 1024
INVALID = "Pixora.json"
INVALID_SCHEDULE = "schedule.json"


def validate_schedule(values):
    if (not isinstance(values, dict) or values.keys() != SCHEDULE.keys()
            or values["palette"] not in actions.OPTIONS["palette"]
            or any(not isinstance(values[key], str)
                   or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", values[key])
                   for key in ("day", "night"))
            or values["day"] == values["night"]):
        raise ValueError(INVALID_SCHEDULE)
    return values


def palette_at(schedule, now=None):
    """Compare local wall time, including schedules crossing midnight."""
    current = (now or datetime.now()).strftime("%H:%M")
    day, night = schedule["day"], schedule["night"]
    light = day <= current < night if day < night else current >= day or current < night
    return "BreezeLight" if light else schedule["palette"]


def validate_portable(data):
    keys = {"version", "preset", "folders", "favorites", "language", "components", "accent",
            "schedule", "automatic", "dolphin", "icons", "updates"}
    if (not isinstance(data, dict) or data.keys() != keys or data["version"] != "pixora-1"
            or data["language"] not in ("system", "en", "de")
            or any(type(data[k]) is not bool for k in ("automatic", "dolphin"))
            or not isinstance(data["accent"], str)
            or not re.fullmatch(r"#[a-fA-F0-9]{6}|", data["accent"])):
        raise ValueError(INVALID)
    actions.validate(data["preset"])
    validate_schedule(data["schedule"])
    if data["components"] is not None and data["components"] != []:
        component_selection(data["components"])
    updates = data["updates"]
    if (not isinstance(updates, dict) or updates.keys() != {"channel", "automatic"}
            or updates["channel"] not in ("stable", "development") or type(updates["automatic"]) is not bool):
        raise ValueError(INVALID)

    def valid_pair(colors):
        return isinstance(colors, list) and len(colors) == 2 and all(
            isinstance(c, str) and c in folders.COLORS for c in colors)

    choice = data["folders"]
    if (not isinstance(choice, list) or len(choice) != 4 or choice[0] not in ("dusk", "pixora")
            or choice[2] not in ("dusk", "pixora") or type(choice[3]) is not bool
            or (choice[1] != list(folders.ORIGINAL) and not valid_pair(choice[1]))):
        raise ValueError(INVALID)
    favorites = data["favorites"]
    if not isinstance(favorites, dict) or any(
            not isinstance(key, str) or not key.strip() or not key.isprintable() or "/" in key or "\\" in key
            or key in folders.PRESETS or not valid_pair(colors) for key, colors in favorites.items()):
        raise ValueError(INVALID)
    icons = data["icons"]
    if not isinstance(icons, dict) or any(not isinstance(i, str) or not isinstance(v, str)
                                         or not i.isprintable() or not v.isprintable()
                                         for i, v in icons.items()):
        raise ValueError(INVALID)
    return data


def load_configuration(path):
    """Recognize both saved selections and complete Pixora settings in one picker."""
    if not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError(INVALID)
    try:
        raw = path.read_bytes()
        values = json.loads(raw.decode("utf-8"))
        if isinstance(values, dict) and values.get("version") == "pixora-1":
            return validate_portable(values)
        if len(raw) > 16384:
            raise ValueError(INVALID)
        return actions.upgrade_preset(values)
    except (RecursionError, json.JSONDecodeError):
        raise ValueError(INVALID) from None


def service_entries(image=None):
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    command = desktop_exec(Path(__file__).resolve(), image)
    autostart = f"""[Desktop Entry]
Type=Application
Name=Pixora day and night
Name[de]=Pixora Tag und Nacht
Exec={command} --watch
OnlyShowIn=KDE;
NoDisplay=true
Terminal=false
"""
    return {
        "automatic": (config / "autostart/org.pixora.Schedule.desktop", autostart.encode()),
        "dolphin": (theme.DATA / "kio/servicemenus/pixora-folder.desktop", service_menu(image)),
    }


def managed(path, expected):
    try:
        check_path(path)
    except RuntimeError:
        return False
    return path.is_file() and path.read_bytes() == expected


def check_path(path):
    root = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    if path == theme.STATE / "schedule.json":
        root = theme.STATE
    elif path.suffix == ".desktop" and path.parent.name == "servicemenus":
        root = theme.DATA
    try:
        destination(root, path.relative_to(root))
    except ValueError:
        raise RuntimeError(str(path)) from None
    if path.exists() and (not path.is_file() or path.stat().st_size > LIMIT):
        raise RuntimeError(str(path))


def preferences():
    values = dict(SCHEDULE)
    path = theme.STATE / "schedule.json"
    check_path(path)
    if path.exists():
        values = validate_schedule(json.loads(path.read_text()))
    return dict(schedule=values, **{k: managed(*v) for k, v in service_entries().items()})


@dataclass(frozen=True)
class Integration:
    path: Path
    before: bytes | None
    after: bytes | None


def cleanup_plan():
    return tuple(Integration(path, data, None) for path, data in service_entries().values()
                 if managed(path, data))


def integration_plan(schedule=None, automatic=None, dolphin=None):
    """Omitted settings belong to another page and must be left alone."""
    if automatic is not None:
        validate_schedule(schedule)
    plan = []
    for key, (path, data) in service_entries().items():
        enable = automatic if key == "automatic" else dolphin
        if enable is None:
            continue
        exists = managed(path, data)
        if enable == exists:
            continue
        check_path(path)
        if not exists and os.path.lexists(path):
            raise RuntimeError(str(path))
        plan.append(Integration(path, data if exists else None, data if enable else None))
    if automatic is None:
        return tuple(plan)
    path = theme.STATE / "schedule.json"
    check_path(path)
    old = path.read_bytes() if path.exists() else None
    if old is not None:
        validate_schedule(json.loads(old))
    new = json.dumps(schedule, sort_keys=True).encode()
    if old != new and (automatic or old or schedule != SCHEDULE):
        plan.append(Integration(path, old, new))
    return tuple(plan)


def apply_integrations(plan):
    allowed = dict(service_entries().values())
    schedule = theme.STATE / "schedule.json"
    done = []
    try:
        for item in plan:
            path = item.path
            if path == schedule:
                if item.after:
                    validate_schedule(json.loads(item.after))
            elif path not in allowed or any(d not in (None, allowed[path]) for d in (item.before, item.after)):
                raise RuntimeError(str(path))
            check_path(path)
            if (path.read_bytes() if path.exists() else None) != item.before:
                raise RuntimeError(str(path))
            mode = 0o600 if path == schedule else 0o700
            store(path, item.after, mode)
            done.append((item, mode))
    except Exception:
        for item, mode in reversed(done):
            store(item.path, item.before, mode)
        raise


def build(*, palette=None, accent=None, schedule=None, automatic=None, dolphin=None):
    """Review only the requested color or integration settings."""
    if palette is not None:
        plan = actions.build("apply", dict(actions.BASE, palette=palette), keys=["palette"])
    else:
        plan = actions.Plan("apply", {}, ())
    if automatic is not None or dolphin is not None:
        plan.integrations = integration_plan(schedule, automatic, dolphin)
    requested = {}
    if automatic:
        roots = [theme.DATA, *map(Path, (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
        for name in ("BreezeLight", schedule["palette"]):
            if not any((root / "color-schemes" / (name + ".colors")).is_file() for root in roots):
                plan.errors.append(name + ".colors")
        requested["palette"] = palette_at(schedule)
    if accent is not None:
        if accent and not re.fullmatch(r"#[a-fA-F0-9]{6}", accent):
            raise ValueError("AccentColor")
        requested["accent_color"] = ",".join(map(str, bytes.fromhex(accent[1:]))) if accent else theme.MISSING
    if requested:
        plan.errors.extend(actions.dependencies(requested))
        history = theme.history()
        for key, new in requested.items():
            old = theme.read(key)
            if new != old:
                if key in history and history[key]["after"] != old:
                    plan.errors.append("Extern geändert. Bitte zuerst den gespeicherten Stand prüfen.")
                plan.changes[key] = (old, new)
    return plan


def execute(plan, **choices):
    if plan.errors or plan != build(**choices):
        raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
    for key, (_, value) in plan.changes.items():
        theme.change(key, value)
    if plan.integrations:
        apply_integrations(plan.integrations)
    if choices.get("automatic"):
        start_watcher()


def start_watcher(*, replacing=False):
    """The same singleton runs immediately and at later KDE logins."""
    subprocess.Popen([*runtime.command(Path(__file__).resolve()), "--watch"], start_new_session=True,
                     env=dict(runtime.HOST_ENV or os.environ, PIXORA_REPLACING="1") if replacing else runtime.HOST_ENV,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def watch():
    if not managed(*service_entries()["automatic"]):
        return
    theme.STATE.mkdir(parents=True, exist_ok=True)
    with destination(theme.STATE, Path("schedule.lock")).open("a") as lock:
        # A watcher using the previous path rechecks its shortcut once a minute.
        deadline = time.monotonic() + (65 if os.getenv("PIXORA_REPLACING") else 0)
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    return
                time.sleep(1)
        previous = None
        while managed(*service_entries()["automatic"]):
            current = preferences()["schedule"]
            target = palette_at(current)
            if target != previous:
                theme.change("palette", target)
                previous = target
            time.sleep(60 - datetime.now().second)


if __name__ == "__main__" and sys.argv[1:] == ["--watch"]:
    watch()
