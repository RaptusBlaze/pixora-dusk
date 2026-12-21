"""Read the same color files that the selected desktop and terminals use."""
from configparser import ConfigParser
from pathlib import Path
from PySide6.QtCore import QUrl

from pixora_packages import ROOT, KITTY_PALETTES, package_source

KDE = ROOT / "kde"
SYSTEM = Path("/usr/share")


def color(config, group, key):
    rgb = config[group].get(key)
    return "#" + bytes(map(int, rgb.split(","))).hex()


def scheme(name):
    config = ConfigParser(interpolation=None)
    config.read((KDE if name.startswith("Pixora") else SYSTEM) / "color-schemes" / (name + ".colors"))
    return {key: color(config, "Colors:" + group, option) for key, group, option in [
        ("window", "Window", "BackgroundNormal"), ("view", "View", "BackgroundNormal"),
        ("text", "Window", "ForegroundNormal"), ("ink", "View", "ForegroundNormal"),
        ("highlight", "Selection", "BackgroundNormal"), ("selected", "Selection", "ForegroundNormal"),
        ("focus", "Selection", "DecorationFocus")]}


def terminal(kitty, variant="classic"):
    if kitty:
        return dict(line.split() for line in package_source(KITTY_PALETTES[variant]).read_text().splitlines()
                    if line.strip() and not line.lstrip().startswith("#"))
    config = ConfigParser()
    config.read(KDE / "konsole/PixoraDusk.colorscheme")
    groups = {"foreground": "Foreground", "background": "Background"}
    groups.update({f"color{i}": f"Color{i % 8}" + ("Intense" if i >= 8 else "") for i in range(16)})
    return {key: color(config, group, "Color") for key, group in groups.items()}


def kde_module(scene, module):
    # Wheels ship their own Qt. Only use plugins on this engine's QML paths.
    return any((Path(base) / "org/kde" / module / "qmldir").is_file()
               for base in scene.engine().importPathList() if base.startswith("/"))


def update(scene, page, options, english, family, size, variant="classic", extra=""):
    alternate = page in options and options[page].currentIndex() > 0
    if page == 0 or (page == 1 and not alternate and kde_module(scene, "kirigami")):
        source = KDE / ("plasma/wallpapers/org.pixora.daycycle/contents/ui/Daycycle.qml" if not page else
                        "plasma/look-and-feel/org.pixora.dusk/contents/splash/Splash.qml")
    else:
        source = ROOT / "scripts/previews/Manager.qml"
    url = QUrl.fromLocalFile(str(source))
    if scene.source() != url:
        scene.setSource(url)
    item = scene.rootObject()
    if not item:
        raise RuntimeError("\n".join(error.toString() for error in scene.errors()))
    if source.name == "Splash.qml":
        item.setProperty("stage", 4)
    elif source.name == "Manager.qml":
        item.setProperty("page", -1)
        item.setProperty("english", english)
        item.setProperty("alternate", alternate)
        if page == 1 and alternate:
            item.setProperty("breezePath", "file:///usr/share/plasma/look-and-feel/org.kde.breeze.desktop/contents/splash/images")
        elif page in (2, 4):
            colors = options[2].currentData() if page == 2 else "BreezeDark" if alternate else "PixoraDusk"
            item.setProperty("paletteData", scheme(colors))
            if page == 4:
                item.setProperty("nativePreview", kde_module(scene, "ksvg"))
                frame = (SYSTEM / "plasma/desktoptheme/default/dialogs/background.svgz" if alternate else
                         KDE / "plasma/desktoptheme/pixora-dusk/dialogs/background.svg")
                item.setProperty("framePath", str(frame))
        elif page == 7:
            item.setProperty("nativePreview", all(kde_module(scene, m) for m in ("kirigami", "plasma/components")))
        elif page in (5, 6, 8):
            item.setProperty("extra", extra)
            item.setProperty("paletteData", terminal(page != 5, variant))
            item.setProperty("family", family if page == 5 else "monospace")
            item.setProperty("points", size if page == 5 else 11)
        item.setProperty("page", page)
