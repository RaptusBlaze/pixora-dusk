"""User-session operations for Pixora. No login manager or panel changes."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
STATE = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "pixora"
CYCLE = "org.pixora.daycycle"
KEYS = {
    "icons": ("kdeglobals", "Icons", "Theme"),
    "splash": ("ksplashrc", "KSplash", "Theme"),
    "terminal": ("konsolerc", "Desktop Entry", "DefaultProfile"),
    "switcher": ("kwinrc", "TabBox", "LayoutName"),
    "palette": ("kdeglobals", "General", "ColorScheme"),
    "style": ("plasmarc", "Theme", "name"),
}
MISSING = "__pixora_unset__"


def run(*args):
    result = subprocess.run(args, text=True, capture_output=True, timeout=20)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or str(args[0]))
    return result.stdout.strip()


def read(key):
    file, group, name = KEYS[key]
    return run("kreadconfig6", "--file", file, "--group", group, "--key", name, "--default", MISSING)


def write(key, value):
    if key in ("palette", "style") and value != MISSING:
        run("plasma-apply-colorscheme" if key == "palette" else "plasma-apply-desktoptheme", value)
    else:
        file, group, name = KEYS[key]
        flags = ["--notify"] if key == "icons" else []
        run("kwriteconfig6", *flags, "--file", file, "--group", group, "--key", name,
            "--delete" if value == MISSING else value)
        if key == "switcher":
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
            if read(key) not in (expected, original):
                raise RuntimeError("Extern geänderte Einstellung bleibt erhalten.")
            write(key, original)
            if read(key) != original:
                raise RuntimeError("KDE hat die Einstellung nicht wiederhergestellt.")
        del data[key]
        save(data)


def terminal_profile(family, size):
    """Use a separate immutable preset for each font selection."""
    import hashlib
    if not 7 <= size <= 32 or any(char in family for char in "\n\r,"):
        raise ValueError("Ungültige Schrift")
    directory = DATA / "konsole"
    base = directory / "PixoraDusk.profile"
    if not base.is_file():
        raise RuntimeError("Zuerst die Pixora-Pakete installieren.")
    if family == "DepartureMono Nerd Font" and size == 10:
        return base.name
    token = hashlib.sha256(f"{family}:{size}".encode()).hexdigest()[:12]
    profile = directory / f"Pixora-{token}.profile"
    content = (f"[Appearance]\nColorScheme=PixoraDusk\nFont={family},{size},-1,5,400,0,0,0,0,0\n"
               f"\n[General]\nName=Pixora · {family} {size}\nParent=FALLBACK/\n")
    if profile.exists():
        if profile.read_text() != content:
            raise RuntimeError("Konsole-Profil wurde extern geändert.")
    else:
        with profile.open("x") as out:
            out.write(content)
    return profile.name
