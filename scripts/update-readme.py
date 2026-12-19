#!/usr/bin/env python3
"""Refresh the custom branch's SVG gallery without any image dependencies."""

import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
THEME = Path("pixora/scalable")
START, END = "<!-- gallery:start -->", "<!-- gallery:end -->"

LABELS = {
    "accessories-dictionary": "Dictionary", "fifteenpuzzle": "Sliding puzzle",
    "edit-clear-history": "Clear history", "emblem-favorite": "Favorite",
    "emblem-music-symbolic": "Music", "face-smile-big": "Smile",
    "get-hot-new-stuff": "Get add-ons", "input-mouse-click-left": "Left click",
    "list-remove": "Remove", "object-group": "Group objects", "tab-new": "New tab",
    "tools-report-bug": "Report a bug", "window-pin": "Pin window",
    "media-skip-forward": "Next track", "media-skip-backward": "Previous track",
    "dialog-password": "Password", "dialog-information": "Information",
    "temperature-normal": "Temperature", "camera-on-symbolic": "Camera active",
    "anydesk": "AnyDesk", "comfyui": "ComfyUI", "digikam": "digiKam",
    "filezilla": "FileZilla", "knotes": "KNotes", "kwin": "KWin", "kwrite": "KWrite",
    "kde-frameworks": "KDE Frameworks", "org.kde.kontact": "Kontact",
    "org.kde.plasma.pager": "Desktop pager", "rustdesk": "RustDesk",
    "showfoto": "Showfoto", "sillytavern": "SillyTavern",
    "sillytavern-tavern": "SillyTavern · Tavern", "t3code-nightly": "T3 Code Nightly",
    "youtube-music": "YouTube Music · Pear", "zone.lykos.stabilitymatrix": "Stability Matrix",
    "start-here-kde": "KDE launcher", "preferences-desktop-filetype-association": "File associations",
    "preferences-web-browser-shortcuts": "Web shortcuts", "preferences-online-accounts": "Online accounts",
    "edit-clear-locationbar-ltr": "Clear text →", "edit-clear-locationbar-rtl": "Clear text ←",
    "view-barcode-qr": "QR code", "media-playlist-repeat-song": "Repeat one",
    "network-wireless": "Wi-Fi", "network-wireless-off": "Wi-Fi off",
    "network-wireless-hotspot": "Wi-Fi hotspot", "network-wireless-disconnected": "Disconnected",
    "network-flightmode-on": "Airplane mode on", "network-flightmode-off": "Airplane mode off",
    "distribute-horizontal-x": "Distribute horizontally", "input-caps-on": "Caps Lock",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def additions(base):
    ancestor = git("merge-base", "HEAD", base).strip()
    original = set(git("ls-tree", "-rz", "--name-only", ancestor, "--", str(THEME)).split("\0"))
    files = git("ls-files", "-zco", "--exclude-standard", "--", str(THEME))
    for name in sorted(set(files.split("\0")) - original):
        path = ROOT / name
        if path.suffix != ".svg":
            continue
        if path.is_symlink() and not path.is_file():
            raise ValueError(f"Broken icon alias: {name}")
        if path.is_file():
            yield path.relative_to(ROOT)


def preview(path):
    url = quote(path.as_posix())
    return f'<a href="{url}"><img src="{url}" alt="{escape(path.stem)}" width="48" height="48"></a>'


def gallery(paths):
    groups = defaultdict(list)
    aliases = defaultdict(list)
    wifi = defaultdict(dict)
    count = 0
    for path in paths:
        if (ROOT / path).is_symlink():
            target = (ROOT / path).resolve().relative_to(ROOT)
            aliases[target].append(path.stem)
            continue
        count += 1
        signal = re.fullmatch(r"network-wireless-(\d+)(-locked|-limited)?", path.stem)
        if signal:
            wifi[int(signal[1])][signal[2]] = preview(path)
            continue
        section = {"apps": "Applications", "actions": "Actions", "status": "Status",
                   "places": "Places and devices", "devices": "Places and devices"}.get(path.parent.name, path.parent.name.title())
        if path.stem.startswith("network-") or path.stem == "view-barcode-qr":
            section = "Network"
        elif path.stem.startswith("media-") or path.stem == "emblem-music-symbolic":
            section = "Media controls"
        elif path.stem.startswith(("org.kde.plasma.", "plasma", "preferences-")) or path.stem in {
            "device-notifier", "start-here-kde", "kde-frameworks", "kwin", "fifteenpuzzle"
        }:
            section = "Plasma and settings"
        label = re.sub(r"^(media-play(back|list)-|network-)|-symbolic$", "", path.stem)
        label = LABELS.get(path.stem, label.replace("-", " ").capitalize())
        groups[section].append((label, path))

    total = sum(map(len, aliases.values()))
    designs = "design" if count == 1 else "designs"
    alias_label = "alias" if total == 1 else "aliases"
    lines = [f"**{count} new {designs}** · **{total} {alias_label}**"]
    for section in sorted(groups, key=lambda s: (s != "Applications", s)):
        entries = sorted(groups[section], key=lambda pair: pair[0].casefold())
        lines.extend(["", f"### {section}", "", "<table>"])
        for i in range(0, len(entries), 4):
            lines.append("<tr>")
            for label, path in entries[i:i+4]:
                lines.append(f'  <td align="center" width="160">{preview(path)}<br>{escape(label)}</td>')
            lines.append("</tr>")
        lines.append("</table>")

    if wifi:
        lines.extend(["", "### Wi-Fi signal strength", "",
                      "| Signal | Open | Secured | Limited access |", "| ---: | :---: | :---: | :---: |"])
        for level, states in sorted(wifi.items()):
            cells = [states.get(key, "—") for key in (None, "-locked", "-limited")]
            lines.append(f"| {level}% | " + " | ".join(cells) + " |")

    if aliases:
        lines.extend(["", "<details>", f"<summary>{total} {alias_label} by target</summary>", "",
                      "| Artwork | Additional icon names |", "| --- | --- |"])
        for target, names in sorted(aliases.items()):
            links = ", ".join(f"`{name}`" for name in names)
            lines.append(f"| [`{target.stem}`]({quote(target.as_posix())}) | {links} |")
        lines.extend(["", "</details>"])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="Upstream branch or revision")
    parser.add_argument("--check", action="store_true", help="Fail if README.md needs updating")
    args = parser.parse_args()
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        parser.error("Expected one ordered pair of gallery markers in README.md")
    try:
        content = gallery(additions(args.base))
    except subprocess.CalledProcessError:
        parser.error("Check the Git history and --base reference. Fetch the base branch and its history.")
    except ValueError as error:
        parser.error(str(error))
    updated = text.split(START)[0] + START + "\n\n" + content + "\n\n" + END + text.split(END)[1]
    if updated != text:
        if args.check:
            parser.exit(1, "Gallery out of date. Run python3 scripts/update-readme.py\n")
        readme.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
