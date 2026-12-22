"""Read-only change plans shared by the preview and the confirmation step."""
from contextlib import nullcontext
from dataclasses import dataclass, field, replace
import json
import os
from pathlib import Path
import re
import shutil

import folder_colors
import pixora_runtime as runtime
import pixora_location as location
import pixora_theme as theme
import pixora_kvantum
from pixora_kvantum import ACCENTS
from pixora_packages import (COMPONENTS, CURSOR, desktop_entry, ICONS, KITTY_EXTRA_FILES, KITTY_FILES, KITTY_PALETTES, LAUNCHER, LAZYVIM,
                             LUALINE, NVIM, P10K, PACKAGES, WATCHER, Item, component_selection, package_source)

DESKTOP = {
    "global": "org.pixora.dusk", "icons": "pixora-dark",
    "cursor": "PixoraDusk", "library": "org.kde.kwin.aurorae",
    "decoration": "__aurorae__svg__Pixora", "border": "Tiny", "automatic": "false",
}
OPTIONS = {
    "splash": ("org.pixora.dusk", "org.kde.breeze.desktop"),
    "palette": ("PixoraDusk", "PixoraEmber", "PixoraMint", "BreezeDark"),
    "style": ("pixora-dusk", "default"),
    "switcher": ("org.pixora.dusk", "thumbnail_grid"),
}
ACTIVATION = {
    "plasma": ("global", "splash", "palette", "style", "switcher"),
    "icons": ("icons",), "cursors": ("cursor",),
    "frames": ("library", "decoration", "border", "automatic"),
    "wallpapers": ("wallpaper",), "konsole": ("terminal",), "kitty": ("kitty",),
}
TOOLS = {"palette": "plasma-apply-colorscheme", "accent_color": "plasma-apply-colorscheme",
         "style": "plasma-apply-desktoptheme",
         "cursor": "plasma-apply-cursortheme", "wallpaper": "qdbus6", "switcher": "qdbus6",
         "library": "qdbus6", "decoration": "qdbus6", "border": "qdbus6", "automatic": "qdbus6"}
BASE = {"version": 2, "widget": "keep", "accent": "auto", **{k: values[0] for k, values in OPTIONS.items()},
        "mode": 0, "panorama": True, "animate": True, "screens": [],
        "terminal": False, "font": "DepartureMono Nerd Font", "size": 10, "kitty": False, "variant": "classic"}


def validate(preset):
    if (not isinstance(preset, dict) or preset.keys() != BASE.keys()
            or any(type(preset[k]) is not type(v) for k, v in BASE.items())
            or preset["variant"] not in KITTY_PALETTES
            or preset["widget"] not in ("keep", "kvantum", "Breeze")
            or preset["accent"] not in ("auto", *ACCENTS)
            or preset["version"] != 2 or any(preset[k] not in choices for k, choices in OPTIONS.items())
            or preset["mode"] not in range(5) or not 7 <= preset["size"] <= 32
            or not 1 <= len(preset["font"]) <= 128 or not preset["font"].isprintable()
            or "," in preset["font"] or not preset["font"].strip()
            or any(type(i) is not int or i < 0 for i in preset["screens"])
            or len(set(preset["screens"])) != len(preset["screens"])):
        raise ValueError("Ungültige Voreinstellung.")
    return preset


def upgrade_preset(preset):
    if isinstance(preset, dict):
        preset = dict(preset)
        preset.setdefault("variant", "classic")
        if (type(preset.get("version")) is int and preset["version"] == 1
                and preset.keys() == BASE.keys() - {"widget", "accent"}):
            preset.update(version=2, widget="keep", accent="auto")
    return validate(preset)


def load_preset(path):
    if path.stat().st_size > 16384:
        raise ValueError("Ungültige Voreinstellung.")
    try:
        return upgrade_preset(json.loads(path.read_text()))
    except (RecursionError, json.JSONDecodeError) as exc:
        raise ValueError("Ungültige Voreinstellung.") from exc


def dependencies(keys):
    keys = set(keys) - {"kitty", "variant", "p10k", *theme.KITTY_EXTRAS}
    tools = {TOOLS[k] for k in keys if k in TOOLS}
    if keys - {"wallpaper"}:
        tools.update(("kreadconfig6", "kwriteconfig6"))
    missing = [tool for tool in tools if not shutil.which(tool)]
    if "decoration" in keys:
        roots = [Path("/usr/lib/qt6/plugins"), Path("/usr/lib64/qt6/plugins"),
                 *Path("/usr/lib").glob("*/qt6/plugins")]
        roots.extend(Path(p) for p in os.getenv("QT_PLUGIN_PATH", "").split(":") if p)
        if not any(list(root.glob("org.kde.kdecoration*/org.kde.kwin.aurorae*.so")) for root in roots):
            missing.append("Aurorae")
    return sorted(missing)


@dataclass
class Plan:
    action: str
    preset: dict
    keys: tuple
    legacy: bool = False
    changes: dict = field(default_factory=dict)
    files: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    kept: list = field(default_factory=list)
    folders: tuple | None = None
    components: tuple | None = None
    saved_components: tuple | None = None
    install_bytes: int = 0
    backup_bytes: int = 0
    mode: str = "update"
    launcher: bool = False
    move: location.Move | None = None
    warnings: list = field(default_factory=list)
    integrations: tuple = ()
    versions: dict = field(default_factory=dict)
    skipped: dict = field(default_factory=dict)

    @property
    def version_only(self):
        return bool(self.versions) and all(item.action == "same" for item in self.files)


def skip_unavailable(plan, packages, keys):
    """Keep complete components in a reviewed batch. Never suppress errors in the source or transaction."""
    items = {item.name: item for item in plan.files}
    if any(item.reason == "source" for item in plan.files):
        return
    skipped = {}
    groups = keys if keys is not None else COMPONENTS
    for key in groups:
        group = [items[n] for required in component_selection((key,)) for n in COMPONENTS[required] if n in items]
        problems = packages.problems(group)
        if problems:
            skipped[key] = next((i for i in group if i.action == "blocked"), problems[0])
            continue
        # Replacing a personal copy is a separate, per-component decision.
        for item in group:
            if item.action == "replace" and (not packages.managed(item.name, item.path)
                                             or packages.entries[item.name]["digest"] != item.old):
                skipped[key] = replace(item, reason="custom")
                break
    if skipped:
        # A shared asset still belongs to the remaining component. A block
        # on that asset itself excludes both groups in the loop above.
        keep = {n for key in groups if key not in skipped for n in COMPONENTS[key]}
        plan.files = [i for i in plan.files if i.name in keep]
        plan.skipped = skipped


def file_size(path):
    if path.is_symlink() or not path.is_dir():
        return path.lstat().st_size
    return sum(file_size(child) for child in path.iterdir())


def check_space(plan, packages=None):
    """Estimate payload and backup bytes on each destination filesystem."""
    volumes = {}

    def need(directory, size):
        while not directory.exists():
            directory = directory.parent
        volume = directory.stat().st_dev
        location, total = volumes.get(volume, (directory, 0))
        volumes[volume] = location, total + size

    for item in plan.files:
        if item.action not in ("add", "replace", "rollback", "relink"):
            continue
        if item.action == "rollback":
            size = file_size(item.backup)
        elif item.name == LAUNCHER:
            size = len(desktop_entry(plan.move.target if plan.move else None).encode())
        elif item.name == CURSOR:
            size = len(os.fsencode(theme.DATA / "icons/PixoraDusk"))
        elif item.name in pixora_kvantum.STYLES:
            size = sum(map(len, pixora_kvantum.files(item.path.name, packages.source / "kde"
                                                     if packages else pixora_kvantum.KDE).values()))
        else:
            size = file_size(packages.asset(item.name) if packages else package_source(item.name))
        need(item.path.parent, size)
        plan.install_bytes += size
        if item.old and item.action != "relink":
            size = file_size(item.path)
            need(theme.DATA, size)
            plan.backup_bytes += size
    for directory, size in volumes.values():
        if shutil.disk_usage(directory).free < size:
            plan.errors.append("Nicht genügend freier Speicherplatz.")
            break


def kvantum_available():
    try:
        from PySide6.QtCore import QPluginLoader
        from PySide6.QtWidgets import QStyleFactory
    except ImportError:
        return False
    if any(key.casefold() == "kvantum" for key in QStyleFactory.keys()):
        return True
    if not runtime.IMAGE:
        return False
    # Check the host's Qt 6 plugin metadata without loading its libraries into the AppImage.
    for lib in ("lib", "lib64", "lib/x86_64-linux-gnu"):
        plugin = Path("/usr") / lib / "qt6/plugins/styles/libkvantum.so"
        if plugin.is_file():
            meta = QPluginLoader(str(plugin)).metaData()
            if meta.get("version", 0) >> 16 == 6 and "kvantum" in meta.get("MetaData", {}).get("Keys", []):
                return True
    return False


def selected_accent(preset):
    if preset["accent"] != "auto":
        return preset["accent"]
    return preset["palette"] if preset["palette"] in ACCENTS else "PixoraDusk"


def application_style(plan, packages):
    current = theme.read("widget")
    choice = plan.preset["widget"]
    uses_kvantum = current.casefold() in ("kvantum", "kvantum-dark")
    if choice == "Breeze":
        return {"widget": "Breeze"}
    if choice == "keep":
        if plan.action == "all" and (current in ("", theme.MISSING) or uses_kvantum) and not kvantum_available():
            return {"widget": "Breeze"}
        return {}
    if not kvantum_available():
        plan.errors.append("Kvantum (Qt 6)")
        return {}
    accent = selected_accent(plan.preset)
    if uses_kvantum and theme.read("kvantum") == accent:
        return {}
    item = packages.inspect("Kvantum/" + accent)
    if item not in plan.files and not packages.online_copy(item):
        plan.files.append(item)
    if item.action == "blocked":
        plan.errors.append(str(item.path))
    config = packages.config / theme.KEYS["kvantum"][0]
    if config.is_symlink():
        plan.errors.append(str(config))
    # Select the theme before switching Qt to the plugin.
    return {"kvantum": accent, "widget": current if uses_kvantum else "kvantum"}


def protected_files(values, screens):
    """Keep packages still referenced after restoration, including older Pixora installs."""
    keep = set()
    if values["kvantum"] in ACCENTS:
        keep.add("Kvantum/" + values["kvantum"])
    if values["global"] == "org.pixora.dusk" or values["splash"] == "org.pixora.dusk":
        keep.update(("plasma/look-and-feel/org.pixora.dusk", "wallpapers/PixoraDawn", "wallpapers/PixoraDusk"))
    if folder_colors.base_theme(values["icons"]) in ICONS:
        keep.update(f"icons/{name}" for name in ICONS)
    if values["cursor"] == "PixoraDusk":
        keep.update((CURSOR, "icons/PixoraDusk"))
    if values["decoration"] == DESKTOP["decoration"]:
        keep.add("aurorae/themes/Pixora")
    if values["switcher"] == "org.pixora.dusk":
        keep.add("kwin/tabbox/org.pixora.dusk")
    if values["style"] == "pixora-dusk":
        keep.update(("plasma/desktoptheme/pixora-dusk", "color-schemes/PixoraDusk.colors"))
    keep.add(f'color-schemes/{values["palette"]}.colors')
    if values["terminal"].startswith("Pixora"):
        keep.update(("konsole/" + values["terminal"], "konsole/PixoraDusk.colorscheme"))
    if values["kitty"] is None:
        keep.update(KITTY_FILES)
    else:
        _, config_text, block = theme.kitty_config()
        if block:
            config_text = config_text[:block.start()] + config_text[block.end():]
        for asset in KITTY_PALETTES.values():
            if asset.removeprefix("kitty/") in values["kitty"] + "\n" + config_text:
                keep.add(asset)
    for screen in screens:
        keep.add("plasma/wallpapers/" + screen["plugin"])
        keep.update(n for n in PACKAGES if n.startswith("wallpapers/") and n in screen.get("image", ""))
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    applets = config / "plasma-org.kde.plasma.desktop-appletsrc"
    if applets.exists():
        content = applets.read_text()
        if "org.pixora." in content:
            keep.update(n for n in PACKAGES if n.startswith(("ksysguard/", "plasma/plasmoids/"))
                        and Path(n).name in content)
            if "org.pixora.dashboard" in content:
                keep.update(n for n in PACKAGES if n.startswith("ksysguard/"))
    twilight = "plasma/wallpapers/org.pixora.twilight"
    daycycle = "plasma/wallpapers/" + theme.CYCLE
    locker = config / "kscreenlockerrc"
    if locker.is_file():
        plugin = theme.run("kreadconfig6", "--file", str(locker), "--group", "Greeter", "--key", "WallpaperPlugin")
        keep.add("plasma/wallpapers/" + plugin)
    service = theme.DATA / "dbus-1/services/org.kde.LogoutPrompt.service"
    if service.is_file() and b"PLASMA_DEFAULT_SHELL=org.pixora.dusk" in service.read_bytes():
        shell = "plasma/shells/org.pixora.dusk"
        keep.add(shell)
        logout = theme.DATA / shell / "contents/logout/Logout.qml"
        keep.add(twilight if logout.is_file() and b"org.pixora.twilight" in logout.read_bytes() else daycycle)
    # The lock screen, desktop and older logout shells can all use Twilight.
    if twilight in keep:
        scene = theme.DATA / twilight / "contents/ui/Twilight.qml"
        if scene.is_file() and b"org.pixora.daycycle" in scene.read_bytes():
            keep.add(daycycle)
        else:
            keep.update(n for n in PACKAGES if n.startswith("wallpapers/PixoraDusk"))
    return keep


def lazyvim_plan(plan, packages):
    plugin = packages.extra_removal(LAZYVIM)
    if plan.action == "restore":
        if plugin:
            plan.files.append(plugin)
            if plugin.action != "remove":
                plan.errors.append(str(plugin.path))
        return

    if not packages.lazyvim_ready():
        plan.errors.append("Keine LazyVim-Konfiguration mit Plugin-Import gefunden.")
        return
    for name in (NVIM, LUALINE, LAZYVIM):
        item = packages.inspect(name)
        if packages.online_copy(item):
            continue
        plan.files.append(item)
        if item.action == "blocked" or (name == LAZYVIM and plugin and plugin.action != "remove"):
            plan.errors.append(str(item.path))
        elif item.action == "replace":
            plan.errors.append("Abweichende Datei. Bitte zuerst die Pakete prüfen.")


def kitty_file_referenced(key, text):
    if key == "kitty_nvim":
        return Path(WATCHER).name in text
    # Kitty loads tab_bar.py implicitly for either of these options.
    return bool(re.search(r"^[ \t]*(?:tab_bar_style\s+custom\b|(?:active_)?tab_title_template\s+.*\{custom\})",
                          text, re.MULTILINE))


def kitty_extra_plan(plan, packages, key):
    path, text, block = theme.kitty_config(key)
    if not path.is_file():
        plan.errors.append(str(path))
        return
    before = block[0] if block else theme.MISSING
    saved = theme.history().get(key)
    # A dotfile sync may have restored the exact pre-install configuration.
    if block and (not saved or before != saved["after"]):
        plan.errors.append("Extern geändert. Bitte zuerst den gespeicherten Stand prüfen.")
        return
    if plan.action == "restore" and not saved:
        return
    after = saved["before"] if plan.action == "restore" else theme.extra_block(key)
    if before != after or plan.action == "restore":
        plan.changes[key] = (before, after)
    asset = KITTY_EXTRA_FILES.get(key)
    if not asset:
        return
    outside = text[:block.start()] + text[block.end():] if block else text
    if kitty_file_referenced(key, outside):
        plan.errors.append(str(path))
        return
    extra_file_plan(plan, packages, asset)


def extra_file_plan(plan, packages, asset):
    existing = packages.extra_removal(asset)
    if existing and existing.action != "remove":
        plan.errors.append(str(existing.path))
    elif plan.action == "restore":
        if existing:
            plan.files.append(existing)
    else:
        item = packages.inspect(asset)
        if packages.online_copy(item):
            return
        if item.action == "blocked":
            plan.errors.append(str(item.path))
        plan.files.append(item)


def p10k_plan(plan, packages):
    saved = theme.history().get("p10k")
    if plan.action == "restore" and not saved:
        return
    current = theme.read("p10k")
    if current == theme.MISSING:
        plan.errors.append("Keine eindeutige Powerlevel10k-Profilzeile in einer regulären .zshrc gefunden.")
        return
    if ((saved and current not in (saved["before"], saved["after"]))
            or (not saved and ".p10k-dusk.zsh" in current)):
        plan.errors.append(str(theme.zshrc_path()))
        return
    target = saved["before"] if plan.action == "restore" else theme.P10K_SOURCE
    if current != target or plan.action == "restore":
        plan.changes["p10k"] = (current, target)
    extra_file_plan(plan, packages, P10K)


def folder_theme(choice, current, *, preview):
    style, pair, drives, linked = choice
    base = folder_colors.base_theme(current)
    return folder_colors.build(*pair, base, style, drives, linked, preview=preview)


def build(action, preset=None, keys=(), legacy=False, *, folders=None, mode="update", launcher=False, image_target=None,
          batch=False):
    """No file creation, config writes or installation while building a plan."""
    preset = validate(BASE if preset is None else preset)
    plan = Plan(action, dict(preset, screens=preset["screens"].copy()), tuple(keys), legacy)
    if action == "setup":
        plan.mode, plan.launcher = mode, launcher
    if folders is not None:
        if action != "apply" or plan.keys != ("icons",):
            raise ValueError("Ungültige Voreinstellung.")
        plan.folders = folders
    packages = theme.packages()
    if plan.launcher and image_target and image_target != runtime.IMAGE:
        plan.move = location.preview(image_target, packages)
        packages.image = image_target
    if action in ("apply", "restore") and plan.keys == ("p10k",):
        p10k_plan(plan, packages)
        return plan
    if action in ("apply", "restore") and plan.keys == ("lazyvim",):
        lazyvim_plan(plan, packages)
        return plan
    if action in ("apply", "restore") and len(plan.keys) == 1 and plan.keys[0] in theme.KITTY_EXTRAS:
        kitty_extra_plan(plan, packages, plan.keys[0])
        return plan
    if action == "recover":
        plan.files = packages.recovery_plan()
        plan.errors.extend(str(i.path) for i in plan.files if i.action == "blocked")
        if packages.mime_changes(plan.files) and not shutil.which("update-mime-database"):
            plan.errors.append("update-mime-database")
        return plan
    if action in ("setup", "install", "all"):
        plan.saved_components = packages.selection()
        plan.components = component_selection(plan.keys) if action == "setup" else plan.saved_components
        plan.files = packages.install_plan(icons=action == "all", components=plan.components,
                                           mode=plan.mode, launcher=plan.launcher)
        if action == "install" and batch:
            skip_unavailable(plan, packages, plan.components)
        plan.errors.extend(packages.problems(plan.files))
        if action == "install":
            plan.versions = packages.version_changes(plan.files)
        if action in ("setup", "install"):
            check_space(plan)
        if action != "all":
            return plan
    history = theme.history()
    if action in ("restore", "remove"):
        if action == "restore" and "kitty" in keys and "variant" not in keys:
            keys = [*keys, "variant"]
        targets = list(history) if action == "remove" else [k for k in keys if k in history]
        screens = {d["id"]: d for d in theme.desktops()} if (
            action == "remove" or any(k.startswith("screen-") for k in targets)) else {}
        values = {k: theme.read(k) for k in theme.KEYS} if action == "remove" else {}
        if action == "remove":
            kitty_keys = ("kitty", *theme.KITTY_EXTRAS)
            try:
                values.update({key: theme.read(key) for key in kitty_keys})
            except (RuntimeError, ValueError, OSError):
                # All these blocks share kitty.conf. Leave them and their
                # assets intact if the file is linked or cannot be parsed.
                values.update(dict.fromkeys(kitty_keys))
        for key in targets:
            entry = history[key]
            before, after = entry["before"], entry["after"]
            if key.startswith("screen-"):
                current = screens.get(before["id"])
                safe = current and (theme.matches(current, after) or theme.matches(current, before))
                if safe:
                    screens[before["id"]] = before
            else:
                current = values[key] if key in values else theme.read(key)
                safe = current in (before, after)
                if safe:
                    values[key] = before
            if safe:
                plan.changes[key] = (current, before)
            elif action == "remove":
                plan.kept.append(key)
            else:
                plan.errors.append(key)
        if action == "remove":
            from pixora_personal_data import cleanup_plan
            plan.integrations = cleanup_plan()
            keep = protected_files(values, screens.values())
            if P10K in packages.entries and "p10k" not in plan.changes:
                # The profile may still be loaded via a hand-edited shell config.
                current = theme.read("p10k")
                zshrc = theme.zshrc_path()
                if ((current == theme.MISSING and (zshrc.exists() or zshrc.is_symlink()))
                        or ".p10k-dusk.zsh" in current):
                    keep.add(P10K)
            for key, asset in KITTY_EXTRA_FILES.items():
                if asset in keep or asset not in packages.entries:
                    continue
                _, text, block = theme.kitty_config(key)
                if block and key in plan.changes:
                    text = text[:block.start()] + text[block.end():]
                if kitty_file_referenced(key, text):
                    keep.add(asset)
            if any(k.startswith("screen-") for k in plan.kept):
                keep.update(n for n in PACKAGES if "wallpapers/" in n)
            plan.files = packages.removal_plan(legacy, keep)
            if packages.mime_changes(plan.files) and not shutil.which("update-mime-database"):
                plan.errors.append("update-mime-database")
        plan.errors.extend(dependencies("wallpaper" if k.startswith("screen-") else k for k in plan.changes))
        return plan

    if action == "apply":
        prerequisites = {
            "wallpaper": "plasma/wallpapers/org.pixora.daycycle/metadata.json",
            "terminal": "konsole/PixoraDusk.profile",
            "style": "plasma/desktoptheme/pixora-dusk/metadata.json",
            "palette": f'color-schemes/{preset["palette"]}.colors',
            "switcher": "kwin/tabbox/org.pixora.dusk/metadata.json",
            "splash": "plasma/look-and-feel/org.pixora.dusk/metadata.json",
        }
        for key in keys:
            if key in prerequisites and (key not in OPTIONS or preset[key] != OPTIONS[key][-1]):
                roots = [theme.DATA, *map(Path, (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"))]
                if key in ("terminal", "wallpaper"):
                    roots = [theme.DATA]
                if not any((root / prerequisites[key]).is_file() for root in roots):
                    plan.errors.append("Bitte zuerst die Pixora-Pakete installieren.")
    if action == "all":
        keys = [*DESKTOP, *OPTIONS, *(k for k in ("terminal", "kitty") if preset[k])]
        if preset["screens"]:
            keys.append("wallpaper")
        if plan.components is not None:
            allowed = {k for c in plan.components for k in ACTIVATION.get(c, ())}
            keys = [key for key in keys if key in allowed]
    if "kitty" in keys:
        if plan.components is None or "nvim" in plan.components:
            keys = [*keys, "variant"]
    plan.errors.extend(dependencies(keys))
    if plan.errors:
        return plan
    desktop = DESKTOP
    if (action == "all" and (plan.components is None or "kvantum" in plan.components)) or "widget" in keys:
        style = application_style(plan, packages)
        desktop = {**DESKTOP, **style}
        keys = [k for k in keys if k != "widget"] + list(style)
    for key in keys:
        if key == "wallpaper":
            by_screen = {d["screen"]: d for d in theme.desktops() if d["screen"] >= 0}
            if (not preset["screens"] and action != "all") or not set(preset["screens"]).issubset(by_screen):
                plan.errors.append("Bildschirm und Tageszeit auswählen.")
            for screen in preset["screens"]:
                if screen not in by_screen:
                    continue
                old = by_screen[screen]
                name = f'screen-{old["id"]}'
                new = dict(old, plugin=theme.CYCLE, **{k: preset[k] for k in ("mode", "panorama", "animate")})
                if name in history and not theme.matches(old, history[name]["after"]):
                    plan.errors.append("Dieser Hintergrund wurde außerhalb von Pixora geändert.")
                if not theme.matches(old, new):
                    plan.changes[name] = (old, new)
            continue
        old = theme.read(key)
        if key == "icons" and plan.folders:
            new = folder_theme(plan.folders, old, preview=True)
        elif key == "kitty":
            variant = preset["variant"]
            asset = KITTY_PALETTES[variant]
            theme.check_kitty(variant)
            new = theme.kitty_block(variant)
            if not any(item.name == asset for item in plan.files):
                item = packages.inspect(asset)
                if not packages.online_copy(item):
                    if item.action == "blocked":
                        plan.errors.append(str(item.path))
                    plan.files.append(item)
        elif key == "variant":
            new = theme.MISSING if preset["variant"] == "classic" else preset["variant"]
        elif key == "terminal":
            new = theme.terminal_profile(preset["font"], preset["size"], preview=True)
            target = theme.DATA / "konsole" / new
            if new != "PixoraDusk.profile" and not target.exists() and old != new:
                plan.files.append(Item("konsole/" + new, target, "profile", None))
        else:
            new = desktop[key] if key in desktop else preset[key]
            if key == "library" and old == "org.kde.kwin.aurorae.v2":
                new = old
        if old != new:
            if key in history and old != history[key]["after"]:
                plan.errors.append("Extern geändert. Bitte zuerst den gespeicherten Stand prüfen.")
            plan.changes[key] = (old, new)
    return plan


def execute(plan, progress=None):
    """Re-read settings and fingerprints so a stale dialog cannot authorize new changes."""
    if plan.errors or plan != build(plan.action, plan.preset, plan.keys, plan.legacy, folders=plan.folders,
                                    mode=plan.mode, launcher=plan.launcher,
                                    image_target=plan.move.target if plan.move else None, batch=bool(plan.skipped)):
        raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
    packages = theme.packages()
    if plan.action == "setup":
        if plan.move:
            packages.image = plan.move.target
        with location.stage(plan.move, plan.warnings) if plan.move else nullcontext():
            packages.install(plan.files, update=True, selection=plan.components, mode=plan.mode,
                             launcher=plan.launcher, progress=progress)
        return packages.backup
    if plan.action == "recover":
        packages.recover(plan.files, progress)
        return
    if (plan.action in ("apply", "restore") and len(plan.keys) == 1
            and plan.keys[0] in ("lazyvim", "p10k", *theme.KITTY_EXTRAS)):
        if plan.action == "restore":
            theme.restore(plan.changes)
            packages.remove(plan.files, progress)
        else:
            packages.install(plan.files, update=True, progress=progress)
            for key, (_, new) in plan.changes.items():
                theme.change(key, new)
        return packages.backup
    if plan.action in ("remove", "restore"):
        theme.restore(plan.changes)
        if plan.action == "remove":
            # A restored wallpaper or KConfig default can resolve to a different
            # effective package. Never remove anything that became active.
            checked = build("remove", legacy=plan.legacy)
            if checked.files != plan.files or checked.integrations != plan.integrations:
                raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
            packages.remove(plan.files, progress)
            if plan.integrations:
                from pixora_personal_data import apply_integrations
                apply_integrations(plan.integrations)
        return
    if plan.action in ("install", "all") or "widget" in plan.keys:
        packages.install([item for item in plan.files if item.action != "profile"], update=True, progress=progress)
    elif plan.action == "apply" and "kitty" in plan.keys and "kitty" not in plan.changes:
        theme.apply_kitty(plan.preset["variant"])
    preset = plan.preset
    screens = []
    for key, (old, new) in plan.changes.items():
        if key.startswith("screen-"):
            screens.append(old["id"])
        elif key == "icons" and plan.folders:
            if folder_theme(plan.folders, old, preview=False) != new:
                raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
            theme.change(key, new)
        elif key == "kitty":
            theme.apply_kitty(plan.preset["variant"])
        elif key == "terminal":
            theme.change(key, theme.terminal_profile(preset["font"], preset["size"]))
        else:
            theme.change(key, new)
    if screens:
        theme.wallpaper(screens, preset["mode"], preset["panorama"], preset["animate"])
    return packages.backup
