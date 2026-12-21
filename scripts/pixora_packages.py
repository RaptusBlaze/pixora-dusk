"""Plan user-local package changes. Never derive deletion targets from a receipt."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

import pixora_kvantum as kvantum

ROOT = Path(__file__).resolve().parents[1]
KDE_PACKAGES = (ROOT / "scripts/dusk-packages.txt").read_text().splitlines()
KITTY = "kitty/themes/Pixora Dusk.conf"
KITTY_PALETTES = {"classic": KITTY, **{
    key: f"kitty/themes/Pixora Dusk {key.title()}.conf" for key in ("plum", "graphite", "espresso")}}
LUALINE = "nvim/site/lua/lualine/themes/pixora-dusk.lua"
WATCHER = "kitty/pixora-nvim.py"
TAB_BAR = "kitty/tab_bar.py"
KITTY_EXTRA_FILES = {"kitty_nvim": WATCHER, "kitty_tabs": TAB_BAR}
KITTY_FILES = {*KITTY_PALETTES.values(), *KITTY_EXTRA_FILES.values()}
NVIM = "nvim/site/colors/pixora-dusk.lua"
LAZYVIM = "lazyvim/zz-pixora-dusk.lua"
P10K = "zsh/p10k-dusk.zsh"
EDITOR_FILES = (NVIM, LUALINE)
EXTRA_FILES = {*KITTY_FILES, *EDITOR_FILES, LAZYVIM, P10K}
PACKAGES = [*KDE_PACKAGES, *EDITOR_FILES]
KVANTUM = kvantum.STYLES[0]
CURSOR = ".icons/PixoraDusk"
LAUNCHER = "applications/org.pixora.ThemeManager.desktop"
APP_ICON = ROOT / "favicon.svg"
DESKTOP_ENTRY = f"""[Desktop Entry]
Type=Application
Name=Pixora Theme Manager
Comment=Manage Pixora desktop settings
Comment[de]=Pixora-Design und Hintergrund einrichten
Exec=python3 -B "{ROOT}/scripts/theme-manager.py"
Icon={APP_ICON}
Categories=Settings;DesktopSettings;
Terminal=false
"""
OLD_DESKTOP_ENTRY = DESKTOP_ENTRY.replace(
    f"Icon={APP_ICON}", f"Icon={ROOT}/kde/plasma/look-and-feel/org.pixora.dusk/contents/splash/mark.svg")
ICONS = ("pixora", "pixora-dark", "pixora-accent")
PROFILE = re.compile(r"konsole/Pixora-[0-9a-f]{12}\.profile")


def package_source(name):
    """Keep installed paths and receipt keys independent of the source tree."""
    return ROOT / ("extras" if name in EXTRA_FILES else "kde") / name


def digest(path):
    """Include entry types and link destinations, never follow nested symlinks."""
    total = hashlib.sha256()

    def visit(item):
        total.update(os.fsencode(item.relative_to(path)) + b"\0")
        if item.is_symlink():
            total.update(b"L" + os.fsencode(os.readlink(item)) + b"\0")
        elif item.is_dir():
            total.update(b"D")
            for child in sorted(item.iterdir()):
                visit(child)
        elif item.is_file():
            total.update(b"F" + hashlib.sha256(item.read_bytes()).digest())
        else:
            raise ValueError(str(item))

    if not path.is_symlink() and not path.exists():
        return None
    visit(path)
    return total.hexdigest()


@dataclass(frozen=True)
class Item:
    name: str
    path: Path
    action: str
    old: str | None
    new: str | None = None
    backup: Path | None = None


def copy_item(source, dest):
    if source.is_symlink():
        dest.symlink_to(os.readlink(source))
    elif source.is_dir():
        shutil.copytree(source, dest, symlinks=True)
    else:
        shutil.copy2(source, dest)


class Packages:
    def __init__(self, data, state, kitty):
        self.data, self.kitty = data, kitty
        self.config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.receipt = state / "packages.json"
        self.entries = json.loads(self.receipt.read_text()) if self.receipt.exists() else {}
        self.links = {CURSOR: data / "icons/PixoraDusk",
                      **{f"icons/{name}": ROOT / name for name in ICONS}}
        self.backup = None

    def destination(self, name):
        if name == CURSOR:
            return Path.home() / CURSOR
        if name == P10K:
            return Path.home() / ".p10k-dusk.zsh"
        if name in KITTY_FILES:
            return self.kitty / name.removeprefix("kitty/")
        if name == LAZYVIM:
            return self.config / "nvim/lua/plugins" / Path(name).name
        if name in kvantum.STYLES:
            return self.config / name
        if name in PACKAGES or name in self.links or name == LAUNCHER or PROFILE.fullmatch(name):
            return self.data / name
        raise ValueError(name)

    def safe_parent(self, name, path):
        base = Path.home() if name in (CURSOR, P10K) else self.kitty if name in KITTY_FILES else self.data
        if name in kvantum.STYLES or name == LAZYVIM:
            base = self.config
        parent = path.parent.resolve()
        # Never follow a redirected plugin directory into a dotfiles checkout.
        if name == LAZYVIM and parent != base.resolve() / "nvim/lua/plugins":
            return False
        return (parent.is_relative_to(base.resolve()) and not parent.is_relative_to(ROOT)
                and not parent.is_relative_to("/usr") and not parent.is_relative_to("/etc"))

    def save(self):
        self.receipt.parent.mkdir(parents=True, exist_ok=True)
        if not self.entries:
            self.receipt.unlink(missing_ok=True)
            return
        with tempfile.NamedTemporaryFile(mode="w", dir=self.receipt.parent, delete=False) as out:
            json.dump(self.entries, out, indent=2)
        os.replace(out.name, self.receipt)

    def record_created(self, name):
        path = self.destination(name)
        self.entries[name] = dict(path=str(path), real=str(path.parent.resolve()), digest=digest(path))
        self.save()

    def managed(self, name, path):
        entry = self.entries.get(name, {})
        return entry.get("path") == str(path) and entry.get("real") == str(path.parent.resolve())

    def install_launcher(self):
        path = self.destination(LAUNCHER)
        if not self.safe_parent(LAUNCHER, path) or path.is_symlink():
            raise RuntimeError(f"Conflict · {path}")
        if path.exists():
            contents = path.read_bytes()
            if contents == DESKTOP_ENTRY.encode():
                return
            if contents != OLD_DESKTOP_ENTRY.encode():
                raise RuntimeError(f"Conflict · {path}")
            # Migrate only the exact old launcher, retaining its ownership status.
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                updated = Path(tmp) / path.name
                updated.write_text(DESKTOP_ENTRY)
                shutil.copymode(path, updated)
                updated.replace(path)
            if self.managed(LAUNCHER, path):
                self.record_created(LAUNCHER)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x") as out:
            out.write(DESKTOP_ENTRY)
        self.record_created(LAUNCHER)

    def inspect(self, name):
        path = self.destination(name)
        if not self.safe_parent(name, path):
            return Item(name, path, "blocked", None)
        old = digest(path)
        if name in self.links:
            target = self.links[name]
            same = path.is_symlink() and os.readlink(path) == str(target)
            action = "same" if same else "blocked" if old else "add"
            return Item(name, path, action, old)
        if name in kvantum.STYLES:
            # Hash the expected two-file directory without writing during review.
            expected = hashlib.sha256(b".\0D")
            for filename, content in sorted(kvantum.files(path.name).items()):
                expected.update(os.fsencode(filename) + b"\0F" + hashlib.sha256(content).digest())
            new = expected.hexdigest()
            action = "add" if not old else "same" if old == new else "blocked"
            return Item(name, path, action, old, new)
        source = package_source(name)
        new = digest(source)
        if not new or path.is_symlink() or (old and path.is_dir() != source.is_dir()):
            action = "blocked"
        elif not old:
            action = "add"
        elif old == new:
            action = "same"
        else:
            action = "replace"
        return Item(name, path, action, old, new)

    def install_plan(self, icons=False, *, extras=True):
        names = (PACKAGES if extras else KDE_PACKAGES) + [CURSOR]
        if extras and (shutil.which("kitty") or self.kitty.is_dir()):
            names.extend(KITTY_PALETTES.values())
        if icons:
            roots = [self.data, *map(Path, (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
            if not any((root / "icons/pixora-dark/index.theme").is_file() for root in roots):
                for name in ICONS:
                    if not (self.data / "icons" / name / "index.theme").is_file():
                        names.append(f"icons/{name}")
        return [self.inspect(name) for name in names]

    def install(self, items, update=False):
        for item in items:
            if item.action == "blocked" or (item.action == "replace" and not update):
                raise RuntimeError(f"Conflict · {item.path}")
            if self.inspect(item.name) != item:
                raise RuntimeError(f"Changed · {item.path}")
        for item in items:
            if item.action == "same":
                continue
            name, path = item.name, item.path
            if not self.safe_parent(name, path):
                raise RuntimeError(f"Conflict · {path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                stage = Path(tmp) / "new"
                if name in self.links:
                    stage.symlink_to(self.links[name])
                else:
                    if name in kvantum.STYLES:
                        kvantum.write(stage, path.name)
                    else:
                        copy_item(package_source(name), stage)
                    if digest(stage) != item.new:
                        raise RuntimeError(f"Changed · {name}")
                if digest(path) != item.old:
                    raise RuntimeError(f"Changed · {path}")
                entry = self.entries.get(name, {}).copy() if self.managed(name, path) else {}
                if item.old:
                    if not self.backup:
                        self.backup = Path(tempfile.mkdtemp(prefix="pixora-backup-", dir=self.data))
                    prior = self.backup / name
                    prior.parent.mkdir(parents=True, exist_ok=True)
                    copy_item(path, prior)
                    if digest(prior) != item.old:
                        raise RuntimeError(f"Backup · {path}")
                    if entry.get("digest") != item.old:
                        entry.update(backup=self.backup.name, previous=item.old)
                    path.rename(Path(tmp) / "old")
                try:
                    stage.rename(path)
                    entry.update(path=str(path), real=str(path.parent.resolve()), digest=digest(path))
                    self.entries[name] = entry
                    self.save()
                except Exception:
                    if not stage.exists() and not stage.is_symlink():
                        path.rename(stage)
                    if item.old:
                        (Path(tmp) / "old").rename(path)
                    raise

    def extra_removal(self, name):
        """Only undo an extra installed by us at this exact path."""
        path = self.destination(name)
        if not self.safe_parent(name, path) or path.is_symlink():
            return Item(name, path, "blocked", None)
        old = digest(path)
        if not old:
            return None
        action = "foreign"
        if self.managed(name, path):
            action = "remove" if old == self.entries[name]["digest"] else "edited"
        return Item(name, path, action, old)

    def removal_plan(self, legacy=False, protected=()):
        names = [CURSOR, *reversed(PACKAGES), *KITTY_PALETTES.values(), LAUNCHER, *(f"icons/{n}" for n in ICONS)]
        names.extend(name for name in kvantum.STYLES if name in self.entries)
        names.extend(n for n in self.entries if PROFILE.fullmatch(n))
        items = []
        names.extend(name for name in (*KITTY_EXTRA_FILES.values(), P10K) if name in self.entries)
        plugin = self.extra_removal(LAZYVIM)
        if plugin:
            items.append(plugin)
            if plugin.action != "remove":
                protected = {*protected, NVIM, LUALINE}
        for name in names:
            path = self.destination(name)
            old = digest(path)
            if not old:
                continue
            backup = None
            if not self.safe_parent(name, path):
                action = "blocked"
            elif name in protected:
                action = "used"
            elif self.managed(name, path):
                entry = self.entries[name]
                action = "remove" if old == entry["digest"] else "edited"
                if action == "remove" and "backup" in entry:
                    action = "blocked"
                    if re.fullmatch(r"pixora-backup-[a-zA-Z0-9_-]+", entry["backup"]):
                        backup = self.data / entry["backup"] / name
                        if not backup.is_symlink() and digest(backup) == entry["previous"]:
                            action = "restore"
            elif name.startswith("icons/pixora") and path.is_dir() and not path.is_symlink():
                if legacy and name not in self.entries and old == digest(ROOT / path.name):
                    action = "remove"
                else:
                    action = "foreign"
            elif name == LAUNCHER:
                if (not path.is_symlink() and path.is_file()
                        and path.read_bytes() in (DESKTOP_ENTRY.encode(), OLD_DESKTOP_ENTRY.encode())):
                    action = "remove" if legacy else "legacy"
                else:
                    action = "foreign"
            elif name not in self.entries and self.inspect(name).action == "same":
                action = "remove" if legacy else "legacy"
            else:
                action = "foreign"
            items.append(Item(name, path, action, old, backup=backup))
        return items

    def remove(self, items):
        for item in items:
            if item.action not in ("remove", "restore"):
                continue
            name, path = item.name, item.path
            if path != self.destination(name) or not self.safe_parent(name, path) or digest(path) != item.old:
                raise RuntimeError(f"Changed · {path}")
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                old = Path(tmp) / "old"
                restored = Path(tmp) / "restored"
                if item.backup:
                    copy_item(item.backup, restored)
                    if digest(restored) != self.entries[name]["previous"]:
                        raise RuntimeError(f"Backup · {path}")
                path.rename(old)
                try:
                    if digest(old) != item.old:
                        raise RuntimeError(f"Changed · {path}")
                    if item.backup:
                        restored.rename(path)
                    self.entries.pop(name, None)
                    self.save()
                except Exception:
                    if item.backup and path.exists():
                        path.rename(restored)
                    old.rename(path)
                    raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--kde-only", action="store_true", help="Skip Kitty and Neovim files")
    parser.add_argument("--launcher", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    home = Path.home()
    data = Path(os.getenv("XDG_DATA_HOME") or home / ".local/share")
    state = Path(os.getenv("XDG_STATE_HOME") or home / ".local/state") / "pixora"
    config = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config")
    packages = Packages(data, state, Path(os.getenv("KITTY_CONFIG_DIRECTORY") or config / "kitty"))
    try:
        if args.launcher:
            if not args.dry_run:
                packages.install_launcher()
            raise SystemExit(0)
        plan = packages.install_plan(extras=not args.kde_only)
        if args.dry_run:
            for item in plan:
                print(item.action, item.path)
        else:
            packages.install(plan, args.update)
            if packages.backup:
                print(f"Backup: {packages.backup}")
            print(f"Pixora Dusk installed in {data}")
    except (RuntimeError, ValueError, OSError) as exc:
        raise SystemExit(str(exc))
