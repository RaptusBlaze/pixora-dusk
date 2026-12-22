"""Plan user-local package changes. Never derive deletion targets from a receipt."""
import argparse
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import pixora_kvantum as kvantum
import pixora_runtime as runtime
import pixora_version

ROOT = Path(__file__).resolve().parents[1]
KDE_GROUPS = {}
for line in (ROOT / "scripts/dusk-packages.txt").read_text().splitlines():
    group, asset = line.split(maxsplit=1)
    KDE_GROUPS.setdefault(group, []).append(asset)
KDE_PACKAGES = list(dict.fromkeys(asset for group in KDE_GROUPS.values() for asset in group))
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
LAUNCHER_ICON = "icons/hicolor/scalable/apps/org.pixora.ThemeManager.svg"
APP_ICON = ROOT / "favicon.svg"


def desktop_path(path, *, command=False):
    """Encode a desktop entry string, including the extra quoting layer in Exec."""
    value = str(path)
    if command:
        value = re.sub(r'(["`$\\])', r'\\\1', value).replace("%", "%%")
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def desktop_exec(script, image=None):
    return " ".join(f'"{desktop_path(arg, command=True)}"' if os.path.isabs(arg) else arg
                    for arg in runtime.command(script, image))


def desktop_entry(image=None, *, checkout=None):
    if checkout:
        command = f'python3 -B "{desktop_path(checkout / "scripts/theme-manager.py", command=True)}"'
        icon = desktop_path(checkout / "favicon.svg")
    else:
        command = desktop_exec(ROOT / "scripts/theme-manager.py", image)
        icon = "org.pixora.ThemeManager" if image or runtime.IMAGE else desktop_path(APP_ICON)
    return f"""[Desktop Entry]
Type=Application
Name=Pixora Theme Manager
Comment=Manage Pixora desktop settings
Comment[de]=Pixora-Design und Hintergrund einrichten
Exec={command}
Icon={icon}
Categories=Settings;DesktopSettings;
Terminal=false
"""


def checkout_launcher(path):
    """Only offer migration for the exact unedited source launcher."""
    if not runtime.IMAGE or not path.is_file() or path.is_symlink() or path.stat().st_size > 16384:
        return False
    content = path.read_bytes()
    match = re.search(rb"^Icon=(/[^\n]+)/favicon\.svg$", content, re.M)
    return bool(match and content == desktop_entry(checkout=Path(os.fsdecode(match[1]))).encode())


DESKTOP_ENTRY = desktop_entry()
OLD_DESKTOP_ENTRY = DESKTOP_ENTRY.replace(
    f"Icon={desktop_path(APP_ICON)}",
    f"Icon={desktop_path(ROOT)}/kde/plasma/look-and-feel/org.pixora.dusk/contents/splash/mark.svg")
ICONS = ("pixora", "pixora-dark", "pixora-accent")
ICON_FILES = tuple(f"icons/{name}" for name in ICONS)
MIME_FILES = ("mime/packages/application-x-safetensors.xml", "mime/packages/pixora-filetypes.xml")
COMPONENTS = {
    "icons": ICON_FILES, **KDE_GROUPS, "cursors": (*KDE_GROUPS["cursors"], CURSOR),
    "kvantum": kvantum.STYLES, "kitty": tuple(KITTY_PALETTES.values()), "nvim": EDITOR_FILES,
    "lazyvim": (LAZYVIM,), "p10k": (P10K,), "mime": MIME_FILES,
}
DEFAULT_SELECTION = ("icons", "plasma", "frames", "cursors", "wallpapers")
PROFILE = re.compile(r"konsole/Pixora-[0-9a-f]{12}\.profile")


def component_selection(names):
    if not isinstance(names, (list, tuple)) or not names or any(
            not isinstance(n, str) or n not in COMPONENTS for n in names):
        raise ValueError("Ungültige Komponentenauswahl.")
    selected = set(names)
    if "lazyvim" in selected:
        selected.add("nvim")
    return tuple(n for n in COMPONENTS if n in selected)


def blocked_components(keys, items):
    """Keep groups intact, including shared files and LazyVim's Neovim dependency."""
    blocked = {item.name for item in items if item.action == "blocked"}
    return tuple(key for key in keys if any(blocked.intersection(COMPONENTS[required])
                                           for required in component_selection((key,))))


def file_digest(content):
    return hashlib.sha256(b".\0F" + hashlib.sha256(content).digest()).hexdigest()


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(data, out, indent=2)
    try:
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def package_source(name):
    """Keep installed paths and receipt keys independent of the source tree."""
    if name == LAUNCHER_ICON:
        return APP_ICON
    if name in ICON_FILES:
        return ROOT / Path(name).name
    if name in MIME_FILES:
        return ROOT / "extras/mime" / Path(name).name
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
    build: dict | None = None
    reason: str = ""


def copy_item(source, dest):
    if source.is_symlink():
        dest.symlink_to(os.readlink(source))
    elif source.is_dir():
        shutil.copytree(source, dest, symlinks=True)
    else:
        shutil.copy2(source, dest)


def valid_entry(entry):
    if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) for k in ("path", "real", "digest")):
        return False
    records = [entry]
    if "recent" in entry:
        recent = entry["recent"]
        if (not isinstance(recent, dict) or type(recent.get("managed")) is not bool
                or not isinstance(recent.get("previous"), str) or not isinstance(recent.get("backup"), str)):
            return False
        records.append(recent)
    for record in records:
        build = record.get("build")
        if build is not None and (not isinstance(build, dict) or not isinstance(build.get("version"), str)
                                  or not isinstance(build.get("revision", ""), str)):
            return False
    return True


class Packages:
    def __init__(self, data, state, kitty, *, source=ROOT, build=None):
        self.data, self.kitty = data, kitty
        self.image = runtime.IMAGE
        self.source = source
        self.build = build or pixora_version.current()
        self.config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
        self.receipt = state / "packages.json"
        self.choice = state / "components.json"
        if self.receipt.is_symlink():
            raise ValueError(str(self.receipt))
        self.entries = json.loads(self.receipt.read_text()) if self.receipt.exists() else {}
        if not isinstance(self.entries, dict) or not all(map(valid_entry, self.entries.values())):
            raise ValueError(str(self.receipt))
        self.links = {CURSOR: data / "icons/PixoraDusk",
                      **{f"icons/{name}": ROOT / name for name in ICONS}}
        self.backup = None

    def asset(self, name):
        source = package_source(name)
        if self.source == ROOT:
            return source
        return self.source / source.relative_to(ROOT)

    def selection(self):
        if self.choice.is_symlink():
            raise ValueError(str(self.choice))
        if not self.choice.exists():
            return None
        names = json.loads(self.choice.read_text())
        return () if names == [] else component_selection(names)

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
        if (name in PACKAGES or name in self.links or name in MIME_FILES
                or name in (LAUNCHER, LAUNCHER_ICON) or PROFILE.fullmatch(name)):
            return self.data / name
        raise ValueError(name)

    def shared_cursor_path(self):
        # Some desktops link ~/.icons directly to the XDG icon directory.
        return self.destination(CURSOR).parent.resolve() == self.links[CURSOR].parent.resolve()

    def safe_parent(self, name, path):
        base = Path.home() if name in (CURSOR, P10K) else self.kitty if name in KITTY_FILES else self.data
        if name == CURSOR and self.shared_cursor_path():
            base = self.data
        if name in kvantum.STYLES or name == LAZYVIM:
            base = self.config
        parent = path.parent.resolve()
        if not path.is_symlink() and ROOT.is_relative_to(parent / path.name):
            return False
        # Never follow a redirected plugin directory into a dotfiles checkout.
        if name == LAZYVIM and parent != base.resolve() / "nvim/lua/plugins":
            return False
        return (parent.is_relative_to(base.resolve()) and not parent.is_relative_to(ROOT)
                and not parent.is_relative_to("/usr") and not parent.is_relative_to("/etc"))

    def save(self):
        if not self.entries:
            self.receipt.unlink(missing_ok=True)
            return
        save_json(self.receipt, self.entries)

    def record_created(self, name):
        path = self.destination(name)
        self.entries[name] = dict(path=str(path), real=str(path.parent.resolve()), digest=digest(path))
        self.save()

    def managed(self, name, path):
        entry = self.entries.get(name, {})
        return entry.get("path") == str(path) and entry.get("real") == str(path.parent.resolve())

    def install_launcher(self):
        item = self.inspect(LAUNCHER)
        path = item.path
        if item.action == "same" and not runtime.IMAGE:
            return
        if not runtime.IMAGE and item.action == "replace" and not self.managed(LAUNCHER, path):
            # Migrate the exact legacy launcher without claiming an unmanaged file.
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                updated = Path(tmp) / path.name
                updated.write_text(DESKTOP_ENTRY)
                shutil.copymode(path, updated)
                updated.replace(path)
            return
        items = [self.inspect(LAUNCHER_ICON), item] if runtime.IMAGE else [item]
        self.install(items, update=True)

    def inspect(self, name, *, copy_icon=False):
        path = self.destination(name)
        if not self.safe_parent(name, path):
            return Item(name, path, "blocked", None, reason="location")
        old = digest(path)
        if name == CURSOR and self.shared_cursor_path():
            # The real package already covers this path. A second swap would
            # overwrite it with a link to itself.
            return Item(name, path, "same", old)
        if name == LAUNCHER:
            new = file_digest(desktop_entry(self.image).encode())
            if old == new:
                action = "same"
            elif not old:
                action = "add"
            elif (self.image != runtime.IMAGE and self.managed(name, path)
                  and old == self.entries[name]["digest"] == file_digest(desktop_entry().encode())):
                # The old shortcut would point at a file that has moved. Keep
                # the original pre-Pixora backup, never offer this path as undo.
                action = "relink"
            elif not path.is_symlink() and (old == file_digest(OLD_DESKTOP_ENTRY.encode()) or
                                           (name not in self.entries and checkout_launcher(path)) or
                                           (self.managed(name, path) and old == self.entries[name]["digest"])):
                action = "replace"
            else:
                action = "blocked"
            return Item(name, path, action, old, new, reason="launcher" if action == "blocked" else "")
        # A link into the temporary AppImage mount would break on exit.
        if runtime.IMAGE and name in ICON_FILES:
            copy_icon = True
        if name in self.links and (not copy_icon or path.is_symlink()):
            target = self.links[name]
            same = path.is_symlink() and os.readlink(path) == str(target)
            if self.source != ROOT and name in ICON_FILES:
                same = False
            if old and not same:
                return Item(name, path, "blocked", old, reason="link" if path.is_symlink() else "occupied")
            return Item(name, path, "same" if same else "add", old)
        if name in kvantum.STYLES:
            # Hash the expected two-file directory without writing during review.
            expected = hashlib.sha256(b".\0D")
            for filename, content in sorted(kvantum.files(path.name, self.source / "kde").items()):
                expected.update(os.fsencode(filename) + b"\0F" + hashlib.sha256(content).digest())
            new = expected.hexdigest()
            action = "add" if not old else "same" if old == new else "blocked"
            if action == "blocked" and self.managed(name, path) and old == self.entries[name]["digest"]:
                action = "replace"
            if action == "blocked":
                reason = "link" if path.is_symlink() else "custom_style"
                return Item(name, path, action, old, new, reason=reason)
            return Item(name, path, action, old, new)
        source = self.asset(name)
        new = digest(source)
        if not new:
            return Item(name, path, "blocked", old, reason="source")
        if path.is_symlink():
            return Item(name, path, "blocked", old, new, reason="link")
        if old and path.is_dir() != source.is_dir():
            return Item(name, path, "blocked", old, reason="occupied")
        if name in ICON_FILES and old and not (path / "index.theme").is_file():
            # A local per-icon overlay must never be replaced by a whole theme.
            reason = "incomplete_theme" if name in self.entries else "overlay"
            return Item(name, path, "blocked", old, new, reason=reason)
        if name in MIME_FILES and name not in self.entries and old == new:
            # An independently installed, identical rule needs no write or ownership transfer.
            return Item(name, path, "same", old, new)
        if name in (LAZYVIM, P10K, LAUNCHER_ICON, *MIME_FILES) and old and (
                not self.managed(name, path) or old != self.entries[name]["digest"]):
            reason = "edited" if self.managed(name, path) else "external"
            return Item(name, path, "blocked", old, new, reason=reason)
        if not old:
            action = "add"
        elif old == new:
            action = "same"
        else:
            action = "replace"
        return Item(name, path, action, old, new)

    def online_copy(self, item):
        return (self.source == ROOT and item.action == "replace" and self.managed(item.name, item.path)
                and self.entries[item.name]["digest"] == item.old
                and bool((self.entries[item.name].get("build") or {}).get("channel")))

    def records_version(self, item):
        """Only relabel unchanged, managed payloads. Local updates preserve online builds."""
        if item.action != "same" or not item.new or not self.managed(item.name, item.path):
            return False
        entry = self.entries[item.name]
        previous = entry.get("build")
        return (entry["digest"] == item.old and previous != self.build
                and (self.source != ROOT or not (previous or {}).get("channel")))

    def version_changes(self, items):
        return {item.name: (pixora_version.display(self.entries[item.name].get("build")),
                            pixora_version.display(self.build))
                for item in items if self.records_version(item)}

    def install_plan(self, icons=False, *, extras=True, components=None, mode="update", launcher=False):
        if components is not None:
            if mode not in ("update", "repair", "reinstall"):
                raise ValueError(mode)
            groups = component_selection(components) if components else ()
            names = dict.fromkeys(name for key in groups for name in COMPONENTS[key])
            if launcher:
                if runtime.IMAGE:
                    names[LAUNCHER_ICON] = None
                names[LAUNCHER] = None
            items = []
            for name in names:
                item = self.inspect(name, copy_icon=name in ICON_FILES)
                owned = self.managed(name, item.path)
                if mode == "update" and self.online_copy(item):
                    # Activation and local refresh must not undo an explicit online update.
                    continue
                if mode == "repair" and item.action == "replace" and name != LAUNCHER:
                    # Preserve local additions and intact files from a different release.
                    if not owned or self.entries[name]["digest"] == item.old:
                        continue
                if mode == "reinstall" and item.action == "same" and owned and item.new:
                    item = replace(item, action="replace")
                items.append(item)
            return items
        names = (PACKAGES if extras else KDE_PACKAGES) + [CURSOR]
        if extras and (shutil.which("kitty") or self.kitty.is_dir()):
            names.extend(KITTY_PALETTES.values())
        if icons:
            roots = [self.data, *map(Path, (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
            if not any((root / "icons/pixora-dark/index.theme").is_file() for root in roots):
                for name in ICONS:
                    if not (self.data / "icons" / name / "index.theme").is_file():
                        names.append(f"icons/{name}")
        items = [self.inspect(name) for name in names]
        return [i for i in items if not self.online_copy(i)]

    def problems(self, items):
        """Check non-file prerequisites without running user configuration."""
        errors = [str(item.path) for item in items if item.action == "blocked"]
        if any(item.name == LAZYVIM for item in items) and not self.lazyvim_ready():
            errors.append("Keine LazyVim-Konfiguration mit Plugin-Import gefunden.")
        if self.mime_changes(items) and not shutil.which("update-mime-database"):
            errors.append("update-mime-database")
        return errors

    def lazyvim_ready(self):
        config = self.config / "nvim"
        setup = config / "lua/config/lazy.lua"
        source = setup.read_text() if setup.is_file() else ""
        source = re.sub(r"--[^\n]*", "", source)
        return ((config / "init.lua").is_file() and "LazyVim/LazyVim" in source
                and bool(re.search(r"""\bimport\s*=\s*["']plugins["']""", source)))

    @staticmethod
    def mime_changes(items):
        return any(item.name in MIME_FILES and item.action in ("add", "replace", "remove", "restore", "recover", "rollback")
                   for item in items)

    def update_mime(self):
        subprocess.run(["update-mime-database", str(self.data / "mime")], check=True, env=runtime.HOST_ENV,
                       capture_output=True, timeout=30)

    def install(self, items, update=False, *, selection=None, mode="update", launcher=False, progress=None):
        items = list(items)
        if selection is not None:
            selection = component_selection(selection)
            if self.choice.is_symlink():
                raise RuntimeError(f"Conflict · {self.choice}")
            if items != self.install_plan(components=selection, mode=mode, launcher=launcher):
                raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
        errors = self.problems(items)
        if errors:
            raise RuntimeError(f"Conflict · {errors[0]}")
        for item in items:
            if item.action == "replace" and not update:
                raise RuntimeError(f"Conflict · {item.path}")
            copy_icon = item.name in ICON_FILES and item.new is not None
            if selection is None and self.inspect(item.name, copy_icon=copy_icon) != item:
                raise RuntimeError(f"Changed · {item.path}")
        self._commit(items, selection, progress)

    def verified_backup(self, name, record):
        folder = record.get("backup", "")
        if not isinstance(folder, str) or not re.fullmatch(r"pixora-backup-[a-zA-Z0-9_-]+", folder):
            return None
        source = self.data / folder / name
        if (source.is_symlink() or source.resolve() != self.data.resolve() / folder / name
                or not source.exists() or digest(source) != record.get("previous")):
            return None
        return source

    def recovery_plan(self):
        """Only offer the last group of replacements, at known destinations."""
        items = []
        for name in dict.fromkeys([LAUNCHER, LAUNCHER_ICON, *(n for group in COMPONENTS.values() for n in group)]):
            entry = self.entries.get(name, {})
            if "recent" not in entry:
                continue
            path = self.destination(name)
            old = digest(path)
            backup = self.verified_backup(name, entry["recent"])
            valid = (self.safe_parent(name, path) and self.managed(name, path) and old
                     and old == entry["digest"] and backup)
            items.append(Item(name, path, "recover" if valid else "blocked", old,
                              entry["recent"]["previous"], backup))
        return items

    def recover(self, items, progress=None):
        if not items or self.recovery_plan() != items or any(i.action != "recover" for i in items):
            raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
        self._commit(items, progress=progress)

    def _prepare(self, item, stage):
        name, path = item.name, item.path
        if item.action in ("restore", "recover"):
            entry = self.entries[name]
            record = entry if item.action == "restore" else entry["recent"]
            if not item.backup or item.backup != self.verified_backup(name, record):
                raise RuntimeError(f"Backup · {path}")
            copy_item(item.backup, stage)
            if digest(stage) != record["previous"]:
                raise RuntimeError(f"Backup · {path}")
            if item.action == "recover" and record["managed"]:
                entry["digest"] = record["previous"]
                entry["build"] = record.get("build")
                del entry["recent"]
            else:
                del self.entries[name]
            return
        if item.action == "remove":
            self.entries.pop(name, None)
            return
        if item.action == "rollback":
            copy_item(item.backup, stage)
        elif name == LAUNCHER:
            stage.write_text(desktop_entry(self.image))
        elif name in self.links and item.new is None:
            stage.symlink_to(self.links[name])
        elif name in kvantum.STYLES:
            kvantum.write(stage, path.name, self.source / "kde")
        else:
            copy_item(self.asset(name), stage)
        new = digest(stage)
        if item.new is not None and new != item.new:
            raise RuntimeError(f"Changed · {name}")
        entry = self.entries[name].copy() if self.managed(name, path) else {}
        if item.old and item.action != "relink":
            if self.backup is None:
                self.data.mkdir(parents=True, exist_ok=True)
                self.backup = Path(tempfile.mkdtemp(prefix="pixora-backup-", dir=self.data))
                for saved in self.entries.values():
                    saved.pop("recent", None)
            prior = self.backup / name
            prior.parent.mkdir(parents=True, exist_ok=True)
            copy_item(path, prior)
            if digest(prior) != item.old:
                raise RuntimeError(f"Backup · {path}")
            managed = entry.get("digest") == item.old
            entry["recent"] = dict(backup=self.backup.name, previous=item.old, managed=managed,
                                   build=entry.get("build") if managed else None)
            if not managed:
                entry.update(backup=self.backup.name, previous=item.old)
        entry.update(path=str(path), real=str(path.parent.resolve()), digest=new,
                     build=item.build if item.action == "rollback" else self.build)
        self.entries[name] = entry

    def _commit(self, items, selection=None, progress=None):
        """Stage all files and backups before replacing any installed asset."""
        original = deepcopy(self.entries)
        self.backup = None
        staged, swapped = [], []
        refresh = saved = committed = False
        try:
            for item in items:
                if self.records_version(item):
                    self.entries[item.name]["build"] = self.build
            items = [item for item in items if item.action != "same"]
            for index, item in enumerate(items):
                if progress:
                    progress(index, 2 * len(items), "backup" if item.old else "prepare", item.name)
                path = item.path
                if path != self.destination(item.name) or not self.safe_parent(item.name, path):
                    raise RuntimeError(f"Conflict · {path}")
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = Path(tempfile.mkdtemp(prefix=".pixora-stage-", dir=path.parent))
                staged.append((item, tmp))
                self._prepare(item, tmp / "new")
            if self.backup:
                records = {n: dict(e["recent"], path=e["path"], real=e["real"])
                           for n, e in self.entries.items() if "recent" in e}
                save_json(self.backup / "manifest.json", dict(
                    created=datetime.now(timezone.utc).isoformat(), files=records))
            for index, (item, tmp) in enumerate(staged, len(staged)):
                if progress:
                    progress(index, 2 * len(items), item.action, item.name)
                path = item.path
                if not self.safe_parent(item.name, path) or digest(path) != item.old:
                    raise RuntimeError(f"Changed · {path}")
                swapped.append((item, tmp))
                if item.old:
                    path.rename(tmp / "old")
                    if digest(tmp / "old") != item.old:
                        raise RuntimeError(f"Changed · {path}")
                if item.action != "remove":
                    (tmp / "new").rename(path)
            if self.mime_changes(items):
                refresh = True
                self.update_mime()
            if items or original != self.entries:
                self.save()
                saved = True
            if selection is not None:
                save_json(self.choice, selection)
            committed = True
            if progress and items:
                progress(2 * len(items), 2 * len(items), items[-1].action, items[-1].name)
        except (Exception, KeyboardInterrupt):
            self.entries = original
            # Keep the original in its staging directory if rollback itself fails.
            for item, tmp in reversed(swapped):
                if item.action != "remove" and not (tmp / "new").exists() and not (tmp / "new").is_symlink():
                    item.path.rename(tmp / "new")
                if (tmp / "old").exists() or (tmp / "old").is_symlink():
                    (tmp / "old").rename(item.path)
            if saved:
                self.save()
            if refresh:
                self.update_mime()
            raise
        finally:
            for item, tmp in staged:
                old = tmp / "old"
                if committed or not (old.exists() or old.is_symlink()):
                    shutil.rmtree(tmp, ignore_errors=True)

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
        names = [CURSOR, *reversed(PACKAGES), *KITTY_PALETTES.values(), LAUNCHER, *reversed(ICON_FILES)]
        names.extend(name for name in (LAUNCHER_ICON, *kvantum.STYLES, *MIME_FILES) if name in self.entries)
        names.extend(n for n in self.entries if PROFILE.fullmatch(n))
        items = []
        names.extend(name for name in (*KITTY_EXTRA_FILES.values(), P10K) if name in self.entries)
        plugin = self.extra_removal(LAZYVIM)
        if plugin:
            items.append(plugin)
            if plugin.action != "remove":
                protected = {*protected, NVIM, LUALINE}
        for name in names:
            if name == CURSOR and self.shared_cursor_path():
                continue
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
                    backup = self.verified_backup(name, entry)
                    action = "restore" if backup else "blocked"
            elif name.startswith("icons/pixora") and path.is_dir() and not path.is_symlink():
                if legacy and name not in self.entries and old == digest(ROOT / path.name):
                    action = "remove"
                else:
                    action = "foreign"
            elif name == LAUNCHER:
                if (not path.is_symlink() and path.is_file()
                        and path.read_bytes() in (desktop_entry(self.image).encode(), OLD_DESKTOP_ENTRY.encode())):
                    action = "remove" if legacy else "legacy"
                else:
                    action = "foreign"
            elif name not in self.entries and self.inspect(name).action == "same":
                action = "remove" if legacy else "legacy"
            else:
                action = "foreign"
            # Dark links to Pixora, and Accent inherits it. Keep their base if
            # either local variant needs to stay after cleanup.
            if name in ICON_FILES[1:] and action not in ("remove", "restore") and not path.is_symlink():
                protected = {*protected, ICON_FILES[0]}
            items.append(Item(name, path, action, old, backup=backup))
        return items

    def remove(self, items, progress=None):
        self._commit([item for item in items if item.action in ("remove", "restore")], progress=progress)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--kde-only", action="store_true", help="Select KDE resources without application extras")
    group.add_argument("--components", metavar="NAMES", help="Comma-separated selection saved for updates")
    group.add_argument("--list-components", action="store_true", help="Show available component names")
    group.add_argument("--restore-backup", action="store_true", help="Restore the last group of replaced files")
    group.add_argument("--launcher", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.list_components:
        print(", ".join(COMPONENTS))
        raise SystemExit(0)
    home = Path.home()
    data = Path(os.getenv("XDG_DATA_HOME") or home / ".local/share")
    state = Path(os.getenv("XDG_STATE_HOME") or home / ".local/state") / "pixora"
    config = Path(os.getenv("XDG_CONFIG_HOME") or home / ".config")
    try:
        packages = Packages(data, state, Path(os.getenv("KITTY_CONFIG_DIRECTORY") or config / "kitty"))
        if args.launcher:
            if not args.dry_run:
                packages.install_launcher()
            raise SystemExit(0)
        selection = None
        if args.restore_backup:
            plan = packages.recovery_plan()
            if not plan:
                raise SystemExit("No backup available.")
            problems = [str(i.path) for i in plan if i.action == "blocked"]
        else:
            if args.components is not None:
                selection = component_selection([n.strip() for n in args.components.split(",")])
            elif args.kde_only:
                selection = tuple(KDE_GROUPS)
            plan = packages.install_plan(components=selection or packages.selection())
            problems = packages.problems(plan)
        if args.dry_run:
            for item in plan:
                print(item.action, item.path)
        if problems:
            raise SystemExit("Conflict · " + "\n".join(problems))
        if args.dry_run:
            raise SystemExit(0)
        if args.restore_backup:
            packages.recover(plan)
            print("Previous files restored.")
        else:
            packages.install(plan, args.update, selection=selection)
            if packages.backup:
                print(f"Backup: {packages.backup}")
            print("Pixora Dusk installed.")
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
