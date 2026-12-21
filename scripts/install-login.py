#!/usr/bin/env python3
"""Install Pixora's day cycle for KDE Plasma Login, or stage a private preview."""

import argparse
import configparser
import hashlib
import json
import os
from pathlib import Path
import pwd
import tempfile


ROOT = Path(__file__).resolve().parents[1]
HOME = Path("/var/lib/plasmalogin")
CONFIG = Path("/etc/plasmalogin.conf")
WALLPAPER = Path("wallpapers/PixoraDawn")
PLUGIN = Path("plasma/wallpapers/org.pixora.login")
STYLE = Path("plasma/desktoptheme/pixora-dusk")
ICONS = Path("icons/pixora-login")
PIXEL_FONT = "DepartureMono Nerd Font,9,-1,5,400,0,0,0,0,0"


def assets(*, static=False):
    # Read before dropping privileges. The greeter needs no access to the checkout.
    files = {}
    for package in (WALLPAPER, STYLE):
        for path in (ROOT / "kde" / package).rglob("*"):
            if path.is_file() and (path.suffix in (".svg", ".json", ".png") or path.name in ("colors", "plasmarc")):
                files[path.relative_to(ROOT / "kde")] = path.read_bytes()
    files[ICONS / "index.theme"] = b"""[Icon Theme]
Name=Pixora Login
Inherits=breeze-dark,hicolor
Directories=scalable

[scalable]
Type=Scalable
Size=16
MinSize=8
MaxSize=512
"""
    names = {name: "actions/" + name for name in (
        "system-shutdown", "system-reboot", "system-suspend", "system-user-prompt",
        "go-next", "go-previous")}
    names.update({"user-identity": "places/user-identity", "input-keyboard": "devices/input-keyboard",
                  "system-user-list": "actions/system-users", "system-hibernate": "actions/system-suspend-hibernate",
                  "password-show-on": "actions/view-visible", "password-show-off": "actions/view-hidden"})
    for name, source in names.items():
        files[ICONS / f"scalable/{name}.svg"] = (ROOT / f"pixora/scalable/{source}.svg").read_bytes()
    if not static:
        # Only the presentation files needed by WallpaperItem. Materialize
        # the shared artwork and scene so no paths point into a user's checkout.
        plugin_files = ["metadata.json", "contents/ui/main.qml", "contents/ui/LoginBackground.qml",
                        "contents/ui/Daycycle.qml"]
        plugin_files.extend(f"contents/images/{shape}-{phase}.png"
                            for shape in ("portrait", "panorama", "wide")
                            for phase in ("dawn", "day", "dusk", "night"))
        for name in plugin_files:
            path = (ROOT / "kde" / PLUGIN / name).resolve(strict=True)
            if not path.is_relative_to(ROOT / "kde/plasma/wallpapers"):
                raise SystemExit(f"Unexpected wallpaper source: {path}")
            files[PLUGIN / name] = path.read_bytes()
    return files


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
    try:
        if path.exists():
            os.chmod(out.name, path.stat().st_mode & 0o777)
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def publish_wallpaper(directory, files):
    """Replace a complete, unedited wallpaper as the greeter account."""
    def manifest(contents):
        return json.dumps({str(k): hashlib.sha256(v).hexdigest() for k, v in contents.items()},
                          sort_keys=True).encode()

    receipt = Path(".pixora-files.json")
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise SystemExit(f"Conflicting login wallpaper: {directory}")
    if directory.exists():
        existing = {}
        for path in directory.rglob("*"):
            if path.is_symlink() or not (path.is_dir() or path.is_file()):
                raise SystemExit(f"Conflicting login asset: {path}")
            if path.is_file():
                existing[path.relative_to(directory)] = path.read_bytes()
        saved = existing.pop(receipt, None)
        if saved != manifest(existing):
            raise SystemExit(f"Unmanaged or edited login wallpaper: {directory}")
        if files == existing:
            return

    directory.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
        stage, old = Path(tmp) / "new", Path(tmp) / "old"
        for name, content in files.items():
            write(stage / name, content)
        write(stage / receipt, manifest(files))
        if directory.exists():
            directory.rename(old)
        try:
            stage.rename(directory)
        except OSError:
            if old.exists():
                old.rename(directory)
            raise


def merge(original, settings):
    """Replace only named KConfig entries, preserving unrelated lines and comments."""
    pending = {group: dict(entries) for group, entries in settings.items()}
    result = []
    group = None
    for line in original.decode().splitlines(keepends=True):
        if line.startswith("["):
            group = line.strip()[1:-1]
        key = line.partition("=")[0].strip()
        if "=" in line and key in settings.get(group, {}):
            line = f"{key}={settings[group][key]}\n"
            pending[group].pop(key, None)
        result.append(line)
    for section, entries in pending.items():
        if not entries:
            continue
        heading = f"[{section}]"
        index = next((i for i, line in enumerate(result) if line.strip() == heading), None)
        if index is None:
            result.append(("\n" if result else "") + heading + "\n")
            index = len(result) - 1
        if not result[index].endswith("\n"):
            result[index] += "\n"
        result[index+1:index+1] = [f"{k}={v}\n" for k, v in entries.items()]
    return "".join(result).encode()


def plan(path, settings, restore, *, alternate=None):
    """Check for conflicts before changing either side of the greeter setup."""
    backup = path.with_name(path.name + ".pixora-before")
    for file in (path, backup):
        if file.is_symlink() or (file.exists() and not file.is_file()):
            raise SystemExit(f"Unsupported configuration path: {file}")
    current = path.read_bytes() if path.exists() else b""
    saved = backup.exists()
    before = backup.read_bytes() if saved else current
    updated = merge(before, settings)
    if saved and current != updated:
        # Accept the previous Pixora font or wallpaper choice, never unrelated edits.
        if alternate is None or current != merge(before, alternate):
            raise SystemExit(f"Configuration has changed. Compare {path} with {backup} before proceeding.")

    def apply():
        if (path.read_bytes() if path.exists() else b"") != current:
            raise SystemExit(f"Concurrent change to {path}")
        if saved and (restore or updated == before):
            write(path, before)
            backup.unlink()
        elif not restore and updated != current:
            if not saved:
                write(backup, current)
            write(path, updated)

    return apply


def configure(home, files, restore, *, pixel_font=False):
    data = home / ".local/share"
    colors = configparser.ConfigParser(interpolation=None)
    colors.optionxform = str
    colors.read_string(files[STYLE / "colors"].decode())
    palette = {group: dict(colors[group]) for group in colors if group.startswith("Colors:")}
    palette.update({"Icons": {"Theme": ICONS.name}, "General": {"ColorScheme": "PixoraDusk"}})
    pixel = {**palette, "General": {**palette["General"], "font": PIXEL_FONT}}
    globals_change = plan(home / ".config/kdeglobals", pixel if pixel_font else palette,
                          restore, alternate=palette if pixel_font else pixel)
    theme_change = plan(home / ".config/plasmarc", {"Theme": {"name": STYLE.name}}, restore)
    if not restore:
        directories = {parent for name in files for parent in (data / name).parents
                       if parent.is_relative_to(home)}
        for directory in directories:
            if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
                raise SystemExit(f"Conflicting login directory: {directory}")
        plugin = {k.relative_to(PLUGIN): v for k, v in files.items() if k.is_relative_to(PLUGIN)}
        static = {k: v for k, v in files.items() if not k.is_relative_to(PLUGIN)}
        for name, content in static.items():
            path = data / name
            if path.is_symlink() or (path.exists() and path.read_bytes() != content):
                raise SystemExit(f"Conflicting login asset: {path}")
        if plugin:
            publish_wallpaper(data / PLUGIN, plugin)
        for name, content in static.items():
            if not (data / name).exists():
                write(data / name, content)
    globals_change()
    theme_change()


def wallpaper_change(config, home, restore, *, static=False):
    wallpaper = home / ".local/share" / WALLPAPER
    dawn = {
        "Greeter": {"WallpaperPluginId": "org.kde.image", "ShowClock": "true"},
        "Greeter][Wallpaper][org.kde.image][General": {"Image": wallpaper.as_uri() + "/", "FillMode": "2"},
    }
    cycle = {**dawn, "Greeter": {"WallpaperPluginId": PLUGIN.name, "ShowClock": "true"}}
    return plan(config, dawn if static else cycle, restore, alternate=cycle if static else dawn)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stage", type=Path, help="create a preview tree without touching system files")
    mode.add_argument("--install", action="store_true")
    mode.add_argument("--restore", action="store_true", help="restore settings, keeping installed assets")
    parser.add_argument("--static", action="store_true", help="use the original fixed Pixora Dawn image")
    parser.add_argument("--pixel-font", action="store_true",
                        help="use the system-installed DepartureMono Nerd Font throughout Plasma Login")
    args = parser.parse_args()
    if args.restore and (args.pixel_font or args.static):
        parser.error("--pixel-font and --static require --install or --stage")
    files = assets(static=args.static or args.restore)
    home, config = HOME, CONFIG
    if args.stage:
        home = args.stage.resolve() / "home"
        config = args.stage.resolve() / "etc/plasmalogin.conf"
        system_change = wallpaper_change(config, home, False, static=args.static)
        configure(home, files, False, pixel_font=args.pixel_font)
    else:
        if os.geteuid() != 0:
            parser.error("Run with sudo to change the system login screen.")
        account = pwd.getpwnam("plasmalogin")
        if (account.pw_dir != str(HOME) or account.pw_uid == 0 or HOME.stat().st_uid != account.pw_uid
                or not CONFIG.is_file() or CONFIG.is_symlink() or CONFIG.stat().st_uid != 0
                or not Path("/usr/lib/plasma-login-greeter").is_file()):
            parser.error("Expected a standard Plasma Login installation with /etc/plasmalogin.conf.")
        system_change = wallpaper_change(config, home, args.restore, static=args.static)
        # Never write into the login user's home as root.
        pid = os.fork()
        if pid == 0:
            os.setgroups([])
            os.setgid(account.pw_gid)
            os.setuid(account.pw_uid)
            configure(home, files, args.restore, pixel_font=args.pixel_font)
            return
        if os.waitpid(pid, 0)[1]:
            raise SystemExit("Greeter setup failed. System configuration left untouched.")
    system_change()
    label = "Pixora Dawn" if args.static else "Pixora Login"
    print("Pixora Login settings restored." if args.restore else f"{label} configured in {config}.")


if __name__ == "__main__":
    main()
