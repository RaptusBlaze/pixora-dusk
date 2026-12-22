"""Build local themes with independent folder and drive artwork."""
import copy
import hashlib
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

import pixora_theme as theme
from pixora_i18n import ENGLISH

SOURCE = theme.ROOT / "pixora-accent"
ARTWORK = theme.ROOT / "pixora/scalable/places"
DEVICES = ARTWORK.parent / "devices"
DRIVES = tuple(path.name.removeprefix("pixora-dusk-")
               for path in sorted(DEVICES.glob("pixora-dusk-drive-*.svg")))
STYLES = {"pixora": "Pixora", "dusk": "Pixora Dusk"}
ORIGINAL = ("original", "original")
ACCENT = "accent"
PRESETS = {"Violett · Himmelblau": ("#484a77", "#8fd3ff"),
           "Violett · Türkis": ("#484a77", "#30e1b9")}
COLORS = {
    "#484a77": "Dusk", "#8fd3ff": "Himmelblau", "#30e1b9": "Türkis",
    "#e3c896": "Beige", "#ffffff": "Weiß", "#fbff86": "Hellgelb",
    "#91db69": "Lindgrün", "#fca790": "Pfirsich", "#eaaded": "Lavendel",
    "#fbb954": "Gold", "#4d9be6": "Blau", "#4d65b4": "Indigo",
    "#a884f3": "Flieder", "#905ea9": "Violett", "#6b3e75": "Pflaume",
    "#1ebc73": "Grün", "#0b5e65": "Petrol", "#0b8a8f": "Blaugrün",
    "#f68181": "Koralle", "#e83b3b": "Rot", "#9e4539": "Rost",
    "#7a3045": "Weinrot", "#831c5d": "Brombeere", "#c32454": "Karmin",
    "#f04f78": "Pink", "#fb6b1d": "Orange", "#cd683d": "Kupfer",
    "#3e3546": "Kontur", "#625565": "Grauviolett", "#966c6c": "Rosenholz",
    "#ab947a": "Sand", "#1e1e1e": "Schwarz", ACCENT: "KDE-Akzentfarbe",
}
SVG = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", SVG[1:-1])


def dusk_layers(path):
    """Map Studio's fixed fills to the roles used by Pixora Accent."""
    root = ET.parse(path).getroot()
    root.set("shape-rendering", "crispEdges")
    definitions = ET.Element(SVG + "defs")
    style = ET.SubElement(definitions, SVG + "style",
                          {"id": "current-color-scheme", "type": "text/css"})
    style.text = ".ColorScheme-Accent { color:#484a77; }"
    for element in list(root):
        color = element.get("fill", "").lower()
        if color in ("#3e3546", "#30e1b9"):
            continue
        if color in ("#905ea9", "#a884f3"):
            overlay = copy.deepcopy(element)
            tab = color == "#905ea9"
            overlay.set("data-pixora-role", "tab" if tab else "rim")
            overlay.set("fill", "#ffffff")
            overlay.set("fill-opacity", "0.16" if tab else "0.36")
            root.append(overlay)
        elif color not in ("#484a77", "#8fd3ff"):
            raise ValueError(f"Unbekannte Farbe in {path.name}: {color}")
        element.attrib.pop("fill")
        element.set("data-pixora-role", "glyph" if color == "#8fd3ff" else "body")
        element.set("class", "ColorScheme-Accent")
        element.set("style", "fill:currentColor")
    root.insert(0, definitions)
    return root


def render(path, body, glyph, style="dusk"):
    if style not in STYLES:
        raise ValueError("Unbekannte Ordnerform.")
    artwork = ARTWORK / (("pixora-dusk-" if style == "dusk" else "") + path.name)
    if (body, glyph) == ORIGINAL:
        return artwork.read_bytes()
    if body not in COLORS or glyph not in COLORS:
        raise ValueError("Unbekannte Ordnerfarbe.")
    root = dusk_layers(artwork) if style == "dusk" else ET.parse(path).getroot()
    return recolor(root, body, glyph)


def recolor(root, body, glyph):
    # Keep secondary details (e.g. controller buttons) darker than the main glyph.
    shades = [float(e.get("fill-opacity")) for e in root
              if e.get("data-pixora-role") == "glyph-shade"]
    for element in list(root):
        role = element.get("data-pixora-role")
        if role in ("tab", "rim") and body == "#484a77":
            # Preserve the reviewed Dusk palette for both built-in presets.
            element.set("fill", "#905ea9" if role == "tab" else "#a884f3")
            element.attrib.pop("fill-opacity", None)
        elif role == "glyph-shade":
            opacity = float(element.get("fill-opacity"))
            if opacity == min(shades):
                root.remove(element)
            else:
                element.set("fill-opacity", str((opacity - min(shades)) / (1 - min(shades))))
        elif element.tag == SVG + "defs" and ACCENT not in (body, glyph):
            root.remove(element)
        elif role in ("body", "shadow-base", "glyph"):
            color = glyph if role == "glyph" else body
            if color != ACCENT:
                element.attrib.pop("class", None)
                element.attrib.pop("style", None)
                element.set("fill", color)
    return ET.tostring(root, encoding="utf-8")


def render_drive(filename, style, colors=ORIGINAL):
    if filename not in DRIVES or style not in STYLES:
        raise ValueError("Unbekanntes Laufwerk.")
    path = DEVICES / (("pixora-dusk-" if style == "dusk" else "") + filename)
    if colors == ORIGINAL:
        return path.read_bytes()
    if not all(c in COLORS for c in colors):
        raise ValueError("Unbekannte Laufwerksfarbe.")
    if style == "dusk":
        return recolor(dusk_layers(path), *colors)

    # Original disks use beige panels and gold contacts. The USB stick and
    # partition diagrams use blues. Preserve outlines and secondary segments.
    root = ET.parse(path).getroot()
    definitions = ET.SubElement(root, SVG + "defs")
    ET.SubElement(definitions, SVG + "style", {"id": "current-color-scheme",
                  "type": "text/css"}).text = ".ColorScheme-Accent { color:#484a77; }"
    for element in root:
        color = element.get("fill", "").lower()
        if color in ("#e3c896", "#4d9be6"):
            role = "body"
        elif color in ("#fbb954", "#8fd3ff", "#484a77") or (
                color == "#3e3546" and element.get("transform") not in (None, "translate(64,64)")
                and filename.startswith("drive-harddisk")):
            role = "glyph"
        else:
            continue
        element.attrib.pop("fill")
        element.set("data-pixora-role", role)
        element.set("class", "ColorScheme-Accent")
        element.set("style", "fill:currentColor")
    return recolor(root, *colors)


def selection(name):
    match = re.fullmatch(
        r"pixora-folders-(?:(pixora|dusk)-)?(accent|original|[0-9a-f]{6})-"
        r"(accent|original|[0-9a-f]{6})-(?:(pixora|dusk)-(fixed|linked)-)?[0-9a-f]{12}", name)
    if match:
        style, body, glyph, drives, mode = match.groups()
        colors = tuple(c if c in (ACCENT, "original") else "#" + c for c in (body, glyph))
        if colors == ORIGINAL or all(c in COLORS for c in colors):
            return style or "dusk", colors, drives or "dusk", mode == "linked"


def base_theme(current):
    """Keep the live base even if desktop activation saved a different undo target."""
    if not selection(current):
        return current
    index = theme.DATA / "icons" / current / "index.theme"
    if index.is_file():
        match = re.search(r"^Inherits=([\w.+-]+),hicolor$", index.read_text(), re.MULTILINE)
        if match:
            return match[1]
    return theme.history().get("icons", {}).get("before", current)


def describe(choice, english):
    style, pair, drives, linked = choice
    names = ENGLISH if english else {}
    original = names.get("Originalfarben", "Originalfarben")
    colors = original if pair == ORIGINAL else " · ".join(names.get(COLORS[c], COLORS[c]) for c in pair)
    drive_colors = colors if linked else original
    return (f"{names.get('Ordner', 'Ordner')} {STYLES[style]} · {colors}\n"
            f"{names.get('Laufwerke', 'Laufwerke')} {STYLES[drives]} · {drive_colors}")


def build(body, glyph, base, style="dusk", drives="dusk", linked=False, *, preview=False):
    # Always inherit the original theme, never chain successive selections.
    if base == theme.MISSING:
        base = "breeze"
    if not re.fullmatch(r"[\w.+-]+", base) or selection(base):
        raise ValueError("Ungültiges Basisdesign.")
    index = (SOURCE / "index.theme").read_text()
    index = re.sub(r"(?m)^Inherits=.*$", f"Inherits={base},hicolor", index)
    index = index.replace("Name=Pixora Accent", "Name=Pixora Folders\nHidden=true")
    index = index.replace("Comment=Pixora folders that follow the KDE accent color\n", "")
    index = re.sub(r"(?m)^Directories=.*$", r"\g<0>,scalable/devices,scalable/status", index)
    for category, context in (("devices", "Devices"), ("status", "Status")):
        index += (f"\n[scalable/{category}]\nSize=16\nContext={context}\n"
                  "Type=Scalable\nMinSize=8\nMaxSize=512\n")
    files = {Path("index.theme"): index.encode()}
    links = {}
    for path in sorted((SOURCE / "scalable").rglob("*")):
        relative = path.relative_to(SOURCE)
        if path.is_symlink() and path.resolve(strict=True).is_relative_to(SOURCE):
            links[relative] = os.readlink(path)
        elif path.parent == SOURCE / "scalable/places" and path.name.startswith("folder"):
            # Accent links fixed colors to the original artwork. Keep Dolphin's
            # explicit color in the selected shape. NixOS has its own Dusk glyph.
            if not path.is_symlink() or path.name == "folder-nixos.svg":
                files[relative] = render(path, body, glyph, style)
            elif path.resolve() == ARTWORK / path.name:
                files[relative] = render(path, *ORIGINAL, style)

    drive_colors = (body, glyph) if linked else ORIGINAL
    for filename in DRIVES:
        files[Path("scalable/devices") / filename] = render_drive(filename, drives, drive_colors)
    for directory in (DEVICES, ARTWORK.parent / "apps"):
        for alias in directory.glob("*.svg"):
            if alias.is_symlink() and alias.resolve().parent == DEVICES and alias.resolve().name in DRIVES:
                relative = Path("scalable") / directory.name / alias.name
                links[relative] = os.path.relpath(Path("scalable/devices") / alias.resolve().name,
                                                  relative.parent)
    if drives == "dusk":
        badge = ARTWORK.parent / "status/pixora-dusk-emblem-unmounted.svg"
        files[Path("scalable/status/emblem-unmounted.svg")] = badge.read_bytes()

    # A new name invalidates KDE's cache and keeps previous themes intact.
    digest = hashlib.sha256()
    for path, content in files.items():
        digest.update(os.fsencode(path) + content)
    for path, target in links.items():
        digest.update(os.fsencode(path) + os.fsencode(target))
    mode = "linked" if linked else "fixed"
    name = (f"pixora-folders-{style}-{body.lstrip('#')}-{glyph.lstrip('#')}-"
            f"{drives}-{mode}-{digest.hexdigest()[:12]}")
    icons = theme.DATA / "icons"
    dest = icons / name
    if os.path.lexists(dest):
        if (dest.is_symlink() or any((dest / p).is_symlink() or (dest / p).read_bytes() != data
                                    for p, data in files.items())
                or any(os.readlink(dest / p) != target for p, target in links.items())):
            raise ValueError("Das lokale Ordnerdesign wurde extern geändert.")
        return name
    if preview:
        return name
    icons.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=icons) as tmp:
        root = Path(tmp)
        for path, data in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(data)
        for path, target in links.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).symlink_to(target)
        for path in links:
            (root / path).resolve(strict=True).relative_to(root.resolve())
        root.rename(dest)
    return name
