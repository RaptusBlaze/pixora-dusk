"""User-session operations for Pixora. No login manager or panel changes."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
STATE = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "pixora"
CYCLE = "org.pixora.daycycle"
KEYS = {
    "global": ("kdeglobals", "KDE", "LookAndFeelPackage"),
    "icons": ("kdeglobals", "Icons", "Theme"),
    "widget": ("kdeglobals", "KDE", "widgetStyle"),
    "kvantum": ("Kvantum/kvantum.kvconfig", "General", "theme"),
    "cursor": ("kcminputrc", "Mouse", "cursorTheme"),
    "library": ("kwinrc", "org.kde.kdecoration2", "library"),
    "decoration": ("kwinrc", "org.kde.kdecoration2", "theme"),
    "border": ("kwinrc", "org.kde.kdecoration2", "BorderSize"),
    "automatic": ("kwinrc", "org.kde.kdecoration2", "BorderSizeAuto"),
    "splash": ("ksplashrc", "KSplash", "Theme"),
    "terminal": ("konsolerc", "Desktop Entry", "DefaultProfile"),
    "switcher": ("kwinrc", "TabBox", "LayoutName"),
    "palette": ("kdeglobals", "General", "ColorScheme"),
    "style": ("plasmarc", "Theme", "name"),
}
MISSING = "__pixora_unset__"
KITTY_THEME = "themes/Pixora Dusk.conf"
KITTY_BLOCK = f"# BEGIN_KITTY_THEME\n# Pixora Dusk\ninclude {KITTY_THEME}\n# END_KITTY_THEME"


def kitty_dir():
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    return Path(os.getenv("KITTY_CONFIG_DIRECTORY") or config / "kitty")


def kitty_config():
    """Read only the native kitten theme block into the manager's undo history."""
    path = kitty_dir() / "kitty.conf"
    if path.is_symlink():
        raise RuntimeError("Verknüpfte kitty.conf bitte direkt in Kitty verwalten.")
    text = path.read_bytes().decode() if path.exists() else ""
    block = re.search(r"^# BEGIN_KITTY_THEME\r?\n(?:#[^\n]*\n)*include [^\n]+\n# END_KITTY_THEME(?=\r?$)",
                      text, re.MULTILINE)
    markers = text.count("# BEGIN_KITTY_THEME"), text.count("# END_KITTY_THEME")
    if markers != ((1, 1) if block else (0, 0)):
        raise RuntimeError("Der Theme-Block in kitty.conf ist nicht eindeutig.")
    return path, text, block


def write_kitty(value):
    path, text, block = kitty_config()
    if value == MISSING:
        if not block:
            return
        # Remove the extra line breaks added when there was no theme block.
        appended = "\n" + block[0] + "\n"
        if text.endswith(appended):
            updated = text.removesuffix(appended)
            if not updated and history().get("kitty", {}).get("created") == str(path):
                path.unlink()
                return
        else:
            updated = text[:block.start()] + text[block.end():]
    elif block:
        updated = text[:block.start()] + value + text[block.end():]
    else:
        updated = text + "\n" + value + "\n"
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        out.write(updated)
    try:
        if path.exists():
            os.chmod(out.name, path.stat().st_mode & 0o777)
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def check_kitty():
    directory = kitty_dir()
    if any(directory.glob("*-theme.auto.conf")):
        raise RuntimeError("Kitty verwendet automatische Farbschemata. Bitte in Kitty auswählen.")
    kitty_config()  # Validate the existing include before installing any files.
    target = directory / KITTY_THEME
    source = ROOT / "kde/kitty" / KITTY_THEME
    if target.is_symlink() or (target.exists() and target.read_bytes() != source.read_bytes()):
        raise RuntimeError("Abweichende Kitty-Palette. Bitte zuerst die Pakete prüfen.")
    return source, target


def packages():
    from pixora_packages import Packages
    return Packages(DATA, STATE, kitty_dir())


def apply_kitty():
    source, target = check_kitty()
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(source.read_bytes())
        packages().record_created("kitty/" + KITTY_THEME)
    change("kitty", KITTY_BLOCK)


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or str(args[0]))
    return result.stdout.strip()


def read(key):
    if key == "kitty":
        block = kitty_config()[2]
        return block[0] if block else MISSING
    file, group, name = KEYS[key]
    return run("kreadconfig6", "--file", file, "--group", group, "--key", name, "--default", MISSING)


def write(key, value):
    if key == "kitty":
        write_kitty(value)
    elif key == "cursor" and value != MISSING:
        run("plasma-apply-cursortheme", value)
    elif key in ("palette", "style") and value != MISSING:
        run("plasma-apply-colorscheme" if key == "palette" else "plasma-apply-desktoptheme", value)
    else:
        file, group, name = KEYS[key]
        run("kwriteconfig6", "--file", file, "--group", group, "--key", name,
            "--delete" if value == MISSING else value)
        if key in ("switcher", "decoration", "library", "border", "automatic"):
            run("qdbus6", "org.kde.KWin", "/KWin", "reconfigure")


def plasma(script):
    result = run("qdbus6", "org.kde.plasmashell", "/PlasmaShell",
                 "org.kde.PlasmaShell.evaluateScript", script)
    try:
        return json.loads(result)
    except ValueError as exc:
        raise RuntimeError(result or "Keine Antwort von Plasma") from exc


def desktops():
    return plasma('''
        print(JSON.stringify(desktopsForActivity(currentActivity()).map(d => {
            const plugin = d.wallpaperPlugin;
            d.currentConfigGroup = ["Wallpaper",plugin,"General"];
            const image = String(d.readConfig("Image",""));
            d.currentConfigGroup = ["Wallpaper","org.pixora.daycycle","General"];
            const flag = (key, fallback) => ["true","1"].includes(String(d.readConfig(key,fallback)));
            return {id:d.id,screen:d.screen,plugin,image,mode:Number(d.readConfig("Mode",0)),
                    panorama:flag("Panorama",false),animate:flag("Animate",true)};
        })))
    ''')


def apply_desktops(changes):
    # Keep each other plugin's own settings intact, including the previous image.
    script = '''
        const all = desktopsForActivity(currentActivity());
        const jobs = %s;
        if (jobs.some(job=>!all.some(d=>d.id===job.id))) throw Error("Desktop nicht verfügbar");
        for (const job of jobs) {
            const d = all.find(item=>item.id===job.id);
            d.wallpaperPlugin = "org.pixora.daycycle";
            d.currentConfigGroup = ["Wallpaper","org.pixora.daycycle","General"];
            d.writeConfig("Mode",job.mode);
            d.writeConfig("Panorama",job.panorama);
            d.writeConfig("Animate",job.animate);
            if (job.plugin !== "org.pixora.daycycle") d.wallpaperPlugin = job.plugin;
        }
        print(JSON.stringify(true));
    ''' % json.dumps(changes, ensure_ascii=True)
    plasma(script)


def save(data):
    if not data:
        (STATE / "settings.json").unlink(missing_ok=True)
        return
    STATE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE, delete=False) as out:
        json.dump(data, out, indent=2)
    os.replace(out.name, STATE / "settings.json")


def history():
    path = STATE / "settings.json"
    return json.loads(path.read_text()) if path.exists() else {}


def change(key, value):
    current = read(key)
    data = history()
    if current == value:
        return
    if key in data and current != data[key]["after"]:
        raise RuntimeError("Extern geändert. Bitte zuerst den gespeicherten Stand prüfen.")
    if key not in data:
        data[key] = {"before": current}
        if key == "kitty" and not (kitty_dir() / "kitty.conf").exists():
            data[key]["created"] = str(kitty_dir() / "kitty.conf")
    data[key]["after"] = value
    save(data)
    try:
        write(key, value)
        if read(key) != value:
            raise RuntimeError("KDE hat die Auswahl nicht übernommen.")
    except Exception:
        data[key]["after"] = read(key)
        save(data)
        raise


def wallpaper(ids, mode, panorama, animate):
    if not (DATA / "plasma/wallpapers" / CYCLE / "metadata.json").is_file():
        raise RuntimeError("Bitte zuerst die Pixora-Pakete installieren.")
    if not ids or mode not in range(5):
        raise ValueError("Bildschirm und Tageszeit auswählen.")
    current = {d["id"]: d for d in desktops()}
    data = history()
    jobs = []
    for ident in ids:
        if ident not in current:
            raise RuntimeError("Bildschirm nicht mehr verfügbar.")
        d = current[ident]
        key = f"screen-{ident}"
        if key in data and not matches(d, data[key]["after"]):
            raise RuntimeError("Dieser Hintergrund wurde außerhalb von Pixora geändert.")
        updated = dict(d, plugin=CYCLE, mode=mode, panorama=panorama, animate=animate)
        data.setdefault(key, {"before": d})["after"] = updated
        jobs.append(updated)
    previous = history()
    save(data)
    try:
        apply_desktops(jobs)
        actual = {d["id"]: d for d in desktops()}
        if any(not matches(actual.get(job["id"], {}), job) for job in jobs):
            raise RuntimeError("Plasma hat die Auswahl nicht vollständig übernommen.")
    except Exception:
        # A failed D-Bus call may still have applied some of the changes.
        # Keep the original backup for any display that has already switched.
        actual = {d["id"]: d for d in desktops()}
        for ident in ids:
            key = f"screen-{ident}"
            if ident in actual and matches(actual[ident], current[ident]):
                if key in previous:
                    data[key] = previous[key]
                else:
                    del data[key]
        save(data)
        raise


def matches(a, b):
    return all(a.get(k) == b[k] for k in ("plugin", "mode", "panorama", "animate"))


def restore(keys):
    data = history()
    for key in keys:
        if key not in data:
            continue
        original, expected = data[key]["before"], data[key]["after"]
        if key.startswith("screen-"):
            now = next((d for d in desktops() if d["id"] == original["id"]), None)
            if now is None or not (matches(now, expected) or matches(now, original)):
                raise RuntimeError("Bildschirm fehlt oder wurde extern geändert.")
            if not matches(now, original):
                apply_desktops([original])
                if not any(d["id"] == original["id"] and matches(d, original) for d in desktops()):
                    raise RuntimeError("Plasma hat den Hintergrund nicht wiederhergestellt.")
        else:
            current = read(key)
            if current not in (expected, original):
                raise RuntimeError("Extern geänderte Einstellung bleibt erhalten.")
            if current != original:
                write(key, original)
            if read(key) != original:
                raise RuntimeError("KDE hat die Einstellung nicht wiederhergestellt.")
        del data[key]
        save(data)


def terminal_profile(family, size, *, preview=False):
    """Use a separate immutable preset for each font selection."""
    import hashlib
    if not 7 <= size <= 32 or any(char in family for char in "\n\r,"):
        raise ValueError("Ungültige Schrift")
    directory = DATA / "konsole"
    base = directory / "PixoraDusk.profile"
    if not preview and not base.is_file():
        raise RuntimeError("Bitte zuerst die Pixora-Pakete installieren.")
    if family == "DepartureMono Nerd Font" and size == 10:
        return base.name
    token = hashlib.sha256(f"{family}:{size}".encode()).hexdigest()[:12]
    profile = directory / f"Pixora-{token}.profile"
    content = (f"[Appearance]\nColorScheme=PixoraDusk\nFont={family},{size},-1,5,400,0,0,0,0,0\n"
               f"\n[General]\nName=Pixora · {family} {size}\nParent=FALLBACK/\n")
    if profile.is_symlink():
        raise RuntimeError("Konsole-Profil wurde extern geändert.")
    if profile.exists():
        if profile.read_text() != content:
            raise RuntimeError("Konsole-Profil wurde extern geändert.")
    elif not preview:
        with profile.open("x") as out:
            out.write(content)
        packages().record_created("konsole/" + profile.name)
    return profile.name
