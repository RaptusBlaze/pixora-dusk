"""User-session operations for Pixora. No login manager or panel changes."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import pixora_runtime as runtime
from pixora_packages import KITTY_PALETTES, package_source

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
    "accent_color": ("kdeglobals", "General", "AccentColor"),
    "style": ("plasmarc", "Theme", "name"),
}
MISSING = "__pixora_unset__"
KITTY_THEME = "themes/Pixora Dusk.conf"
KITTY_BLOCK = f"# BEGIN_KITTY_THEME\n# Pixora Dusk\ninclude {KITTY_THEME}\n# END_KITTY_THEME"
KITTY_EXTRAS = {
    "kitty_nvim": "dynamic_background_opacity yes\nwatcher pixora-nvim.py",
    "kitty_style": ("tab_bar_style powerline\ncursor_trail 80\n"
                    "cursor_trail_decay 0.06 0.14\nbackground_blur 12"),
    "kitty_tabs": "tab_bar_style custom",
}


def extra_block(key):
    marker = "PIXORA_" + key.upper()
    return f"# BEGIN_{marker}\n{KITTY_EXTRAS[key]}\n# END_{marker}"


def kitty_dir():
    config = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    return Path(os.getenv("KITTY_CONFIG_DIRECTORY") or config / "kitty")


P10K_SOURCE = "source ~/.p10k-dusk.zsh"
# Switch one explicit profile load. Never source the user's shell during review.
P10K_LOAD = re.compile(
    r'^(?:\[\[ ! -f ~/\.p10k\.zsh \]\] \|\| )?(?:source|\.)[ \t]+'
    r'(?:~/\.p10k[-.\w]*\.zsh|"\$HOME/\.p10k[-.\w]*\.zsh"|\$HOME/\.p10k[-.\w]*\.zsh)'
    r'(?=[ \t]*(?:#.*)?\r?$)', re.MULTILINE)


def zshrc_path():
    return Path(os.getenv("ZDOTDIR") or Path.home()) / ".zshrc"


def p10k_config():
    path = zshrc_path()
    if path.is_symlink() or not path.is_file():
        return path, "", None
    text = path.read_bytes().decode()
    loads = list(P10K_LOAD.finditer(text))
    if len(loads) != 1:
        return path, text, None
    load = loads[0]
    outside = text[:load.start()] + text[load.end():]
    if any(".p10k-dusk.zsh" in line.split("#", 1)[0] for line in outside.splitlines()):
        return path, text, None
    return path, text, load


def write_p10k(value):
    path, text, load = p10k_config()
    if not load or not P10K_LOAD.fullmatch(value):
        raise RuntimeError(f"Conflict · {path}")
    updated = text[:load.start()] + value + text[load.end():]
    replace_config(path, updated)


def kitty_config(key="kitty"):
    """Keep the native kitten theme and each optional extra independent."""
    path = kitty_dir() / "kitty.conf"
    if path.is_symlink():
        raise RuntimeError("Verknüpfte kitty.conf bitte direkt in Kitty verwalten.")
    text = path.read_bytes().decode() if path.exists() else ""
    marker = "KITTY_THEME" if key == "kitty" else "PIXORA_" + key.upper()
    body = r"(?:#[^\n]*\n)*include [^\n]+\n" if key == "kitty" else r"(?:[^\n]*\n)*?"
    block = re.search(rf"^# BEGIN_{marker}\r?\n{body}# END_{marker}(?=\r?$)", text, re.MULTILINE)
    markers = text.count("# BEGIN_" + marker), text.count("# END_" + marker)
    if markers != ((1, 1) if block else (0, 0)):
        raise RuntimeError("Der Theme-Block in kitty.conf ist nicht eindeutig.")
    return path, text, block


def write_kitty(value, key="kitty"):
    path, text, block = kitty_config(key)
    if value == MISSING:
        if not block:
            return
        # Undo the surrounding newlines we added, keeping a separator if the
        # user appended a setting to a file that originally had no final LF.
        before, appended, after = text.partition("\n" + block[0] + "\n")
        if appended:
            if before and after and not before.endswith("\n") and not after.startswith(("\n", "\r\n")):
                before += "\n"
            updated = before + after
            if not updated and history().get(key, {}).get("created") == str(path):
                path.unlink()
                return
        else:
            updated = text[:block.start()] + text[block.end():]
    elif block:
        updated = text[:block.start()] + value + text[block.end():]
    elif key == "kitty_style" and (tabs := kitty_config("kitty_tabs")[2]):
        # Kitty uses the last tab_bar_style. The separate tab bar takes precedence.
        updated = text[:tabs.start()] + value + "\n\n" + text[tabs.start():]
    else:
        updated = text + "\n" + value + "\n"
    replace_config(path, updated)


def replace_config(path, updated):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        out.write(updated)
    try:
        if path.exists():
            os.chmod(out.name, path.stat().st_mode & 0o777)
        os.replace(out.name, path)
    finally:
        Path(out.name).unlink(missing_ok=True)


def kitty_block(variant):
    filename = KITTY_PALETTES[variant].removeprefix("kitty/")
    return f"# BEGIN_KITTY_THEME\n# {Path(filename).stem}\ninclude {filename}\n# END_KITTY_THEME"


def check_kitty(variant="classic"):
    directory = kitty_dir()
    if any(directory.glob("*-theme.auto.conf")):
        raise RuntimeError("Kitty verwendet automatische Farbschemata. Bitte in Kitty auswählen.")
    kitty_config()  # Validate the existing include before installing any files.
    target = directory / KITTY_PALETTES[variant].removeprefix("kitty/")
    source = package_source(KITTY_PALETTES[variant])
    owner = packages()
    if target.is_symlink() or (target.exists() and target.read_bytes() != source.read_bytes()
                               and not owner.online_copy(owner.inspect(KITTY_PALETTES[variant]))):
        raise RuntimeError("Abweichende Kitty-Palette. Bitte zuerst die Pakete prüfen.")
    return source, target


def packages():
    from pixora_packages import Packages
    return Packages(DATA, STATE, kitty_dir())


def apply_kitty(variant="classic"):
    source, target = check_kitty(variant)
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(source.read_bytes())
        packages().record_created(KITTY_PALETTES[variant])
    change("kitty", kitty_block(variant))


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=20, env=runtime.HOST_ENV)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or str(args[0]))
    return result.stdout.strip()


def variant_path():
    path = DATA / "nvim/pixora/terminal-variant"
    if path.is_symlink() or path.parent.resolve() != DATA.resolve() / "nvim/pixora":
        raise RuntimeError(f"Conflict · {path}")
    return path


def read(key):
    if key == "p10k":
        load = p10k_config()[2]
        return load[0] if load else MISSING
    if key == "variant":
        path = variant_path()
        if not path.exists():
            return MISSING
        raw = path.read_text()
        if raw not in {v + "\n" for v in KITTY_PALETTES}:
            raise RuntimeError(f"Conflict · {path}")
        return raw.strip()
    if key == "kitty" or key in KITTY_EXTRAS:
        block = kitty_config(key)[2]
        return block[0] if block else MISSING
    file, group, name = KEYS[key]
    return run("kreadconfig6", "--file", file, "--group", group, "--key", name, "--default", MISSING)


def accent_hex(value):
    """Translate KConfig's RGB(A) value for plasma-apply-colorscheme."""
    if value in ("", "transparent", MISSING):
        return "transparent"
    if re.fullmatch(r"#[a-fA-F0-9]{6}(?:[a-fA-F0-9]{2})?", value):
        return value
    fields = value.split(",")
    if len(fields) not in (3, 4) or any(not v.isdecimal() or int(v) > 255 for v in fields):
        raise ValueError(f"AccentColor · {value}")
    if len(fields) == 4:
        fields.insert(0, fields.pop())
    return "#" + bytes(map(int, fields)).hex()


def write(key, value):
    if key == "p10k":
        write_p10k(value)
    elif key == "variant":
        path = variant_path()
        if value == MISSING:
            path.unlink(missing_ok=True)
        else:
            if value not in KITTY_PALETTES:
                raise ValueError(value)
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
                out.write(value + "\n")
            os.replace(out.name, path)
    elif key == "kitty" or key in KITTY_EXTRAS:
        write_kitty(value, key)
    elif key == "cursor" and value != MISSING:
        run("plasma-apply-cursortheme", value)
    elif key == "accent_color":
        # The command updates the palette, but does not persist AccentColor.
        color = accent_hex(value)
        old = read(key)
        cmd = ("kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "General", "--key", "AccentColor")
        run(*cmd, "--delete" if value == MISSING else value)
        try:
            run("plasma-apply-colorscheme", "--accent-color", color)
        except (RuntimeError, OSError, subprocess.SubprocessError):
            run(*cmd, "--delete" if old == MISSING else old)
            raise
    elif key in ("palette", "style") and value != MISSING:
        run("plasma-apply-colorscheme" if key == "palette" else "plasma-apply-desktoptheme", value)
    else:
        file, group, name = KEYS[key]
        flags = ["--notify"] if key == "icons" else []
        run("kwriteconfig6", *flags, "--file", file, "--group", group, "--key", name,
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
    if (key in data and current != data[key]["after"]
            and not (key in KITTY_EXTRAS and current == data[key]["before"] == MISSING)
            and not (key == "p10k" and current == data[key]["before"])):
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
