#!/usr/bin/env python3
"""Refresh the icon and Plasma galleries without image dependencies."""

import argparse
from collections import defaultdict
from html import escape
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
THEME = Path("pixora/scalable")

LABELS = {
    "ai.opencode.desktop": "OpenCode", "clion": "CLion", "codium": "VSCodium",
    "dbeaver": "DBeaver", "io.github.CoderDayton.nightcap": "Nightcap",
    "jetbrains-toolbox": "JetBrains Toolbox", "org.localsend.localsend_app": "LocalSend",
    "pycharm": "PyCharm", "virt-manager": "Virtual Machine Manager",
    "com.usebottles.bottles": "Bottles",
    "libreoffice-startcenter": "LibreOffice",
    "gmic_qt": "G'MIC-Qt", "GammaRay": "GammaRay",
    "io.github.eugeniosegala.mako": "MAKO Renderer",
    "vkcube": "Vulkan Cube", "vkcubepp": "Vulkan Cube PP",
    "application-x-keepassxc": "KeePassXC (KDBX)",
    "io.github.Faugus.faugus-launcher": "Faugus Launcher",
    "jdownloader": "JDownloader", "losslesscut": "LosslessCut",
    "network-server-nas": "NAS",
    "application-x-python-wheel": "Python wheel",
    "application-x-python-zipapp": "Python ZIP app",
    "text-x-cython": "Cython",
    "application-x-python-bytecode": "Python bytecode",
    "application-x-ipynb+json": "Jupyter Notebook",
    "text-x-python": "Python",
    "application-x-tar": "TAR", "application-x-compressed-tar": "TAR.GZ",
    "application-x-xz-compressed-tar": "TAR.XZ", "application-x-bzip2-compressed-tar": "TAR.BZ2",
    "application-x-zstd-compressed-tar": "TAR.ZST", "application-x-lzma-compressed-tar": "TAR.LZMA",
    "t3code": "T3 Code",
    "text-plain": "Plain text",
    "application-x-docker-compose": "Docker Compose",
    "application-x-taskfile": "Taskfile",
    "text-x-dockerfile": "Dockerfile",
    "text-x-earthfile": "Earthfile",
    "text-x-gradle": "Gradle",
    "text-x-jenkinsfile": "Jenkinsfile",
    "text-x-just": "Justfile",
    "text-x-maven+xml": "Maven",
    "text-x-meson": "Meson",
    "text-x-ninja": "Ninja",
    "text-x-procfile": "Procfile",
    "text-x-rakefile": "Rakefile",
    "text-x-scons": "SCons",
    "text-x-shellscript": "Shell script",
    "text-x-vagrantfile": "Vagrantfile",
    "application-x-cargo-toml": "Cargo.toml",
    "application-x-cargo-lock": "Cargo.lock",
    "application-x-package-json": "package.json",
    "application-x-package-lock": "package-lock.json",
    "application-x-pnpm-lock": "pnpm-lock.yaml",
    "text-x-yarn-lock": "yarn.lock",
    "application-x-pyproject-toml": "pyproject.toml",
    "text-x-python-requirements": "requirements.txt",
    "application-x-pipfile": "Pipfile",
    "application-x-uv-lock": "uv.lock",
    "text-x-tox-ini": "tox.ini",
    "text-x-go-mod": "go.mod",
    "text-x-go-sum": "go.sum",
    "application-x-gitlab-ci": ".gitlab-ci.yml",
    "text-x-dockerignore": ".dockerignore",
    "text-x-ansible-cfg": "ansible.cfg",
    "text-x-flake-nix": "flake.nix",
    "application-x-flake-lock": "flake.lock",
    "text-x-git-ignore": ".gitignore",
    "text-x-git-attributes": ".gitattributes",
    "text-x-git-modules": ".gitmodules",
    "text-x-git-config": ".gitconfig",
    "text-x-editorconfig": ".editorconfig",
    "application-x-code-workspace": "VS Code workspace",
    "application-x-tsconfig": "tsconfig.json",
    "application-x-jsconfig": "jsconfig.json",
    "text-x-npmrc": ".npmrc",
    "text-x-prettierrc": ".prettierrc",
    "application-x-eslintrc": ".eslintrc.json",
    "application-x-clang-format": ".clang-format",
    "text-x-readme": "README",
    "text-x-copying": "LICENSE / COPYING",
    "text-x-changelog": "CHANGELOG",
    "text-x-install": "INSTALL",
    "text-x-contributing": "CONTRIBUTING.md",
    "text-x-code-of-conduct": "CODE_OF_CONDUCT.md",
    "text-x-security-policy": "SECURITY.md",
    "text-x-codeowners": "CODEOWNERS",
    "text-x-authors": "AUTHORS",
    "text-x-credits": "CREDITS",
    "text-x-todo-txt": "TODO",
    "text-x-roadmap": "ROADMAP.md",
    "application-pkix-cert": "Certificate (CER / CRT)",
    "application-vnd.flatpak.repo": "Flatpak repository",
    "application-vnd.flatpak.ref": "Flatpak reference",
    "application-vnd.flatpak": "Flatpak",
    "application-vnd.rar": "RAR",
    "application-x-7z-compressed": "7z",
    "application-zip": "ZIP", "application-json": "JSON", "application-x-pacman": "Pacman",
    "application-x-safetensors": "SafeTensors",
    "application-x-blender-cube": "Blender · Cube (extra)",
    "application-x-gguf": "GGUF", "application-x-ckpt": "Checkpoint (CKPT)",
    "application-x-onnx": "ONNX", "application-x-pytorch": "PyTorch (PT)",
    "application-x-npy": "NumPy (NPY / NPZ)", "application-jsonl": "JSON Lines",
    "image-webp": "WebP", "image-avif": "AVIF", "image-jxl": "JPEG XL",
    "image-vnd.adobe.photoshop": "Photoshop (PSD)", "application-x-blender": "Blender",
    "image-x-exr": "OpenEXR", "image-openraster": "OpenRaster",
    "model-stl": "STL", "model-obj": "Wavefront OBJ", "model-3mf": "3MF",
    "model-gltf-binary": "glTF / GLB", "application-zstd": "Zstandard",
    "application-vnd.sqlite3": "SQLite", "application-x-dotenv": ".env",
    "text-x-systemd-unit": "Systemd and D-Bus services", "text-x-nfo": "NFO",
    "application-x-desktop": "Desktop entry", "application-vnd.apache.parquet": "Apache Parquet",
    "audio-flac": "FLAC", "audio-x-opus+ogg": "Opus", "video-matroska": "Matroska",
    "video-mp4": "MP4", "application-x-subrip": "Subtitles (SRT / ASS)",
    "accessories-dictionary": "Dictionary", "fifteenpuzzle": "Sliding puzzle",
    "edit-clear-history": "Clear history", "emblem-favorite": "Favorite",
    "project-open": "Open project", "quickopen": "Quick open",
    "quickopen-class": "Symbol outline", "output_win": "Output panel",
    "vcs-branch": "VCS branch", "korg-todo": "KOrganizer tasks",
    "document-multiple": "Multiple documents", "document-swap": "Switch documents",
    "document-export": "Export document", "bookmark-remove": "Remove bookmark",
    "format-indent-less": "Decrease indent", "format-indent-more": "Increase indent",
    "format-text-capitalize": "Capitalize", "format-text-lowercase": "Lowercase",
    "format-text-uppercase": "Uppercase", "format-text-superscript": "Superscript",
    "tab-detach": "Detach tab", "view-close": "Close view",
    "view-split-top-bottom": "Split view horizontally",
    "emblem-music-symbolic": "Music", "face-smile-big": "Smile",
    "get-hot-new-stuff": "Get add-ons", "input-mouse-click-left": "Left click",
    "list-remove": "Remove", "object-group": "Group objects", "tab-new": "New tab",
    "mail-reply-sender": "Reply to sender",
    "non-starred": "Not starred",
    "kdeconnect-tray": "KDE Connect tray", "krdc": "KRDC",
    "irc-voice": "Megaphone", "message-new": "New message",
    "document-send": "Send", "document-send-rtl": "Send (RTL)",
    "view-conversation-balloon": "Conversation", "mail-attachment": "Attachment",
    "network-mobile-off": "Mobile network off", "network-mobile-available": "Mobile network available",
    "network-mobile-0": "Mobile signal 0%", "network-mobile-20": "Mobile signal 20%",
    "network-mobile-60": "Mobile signal 60%", "network-mobile-80": "Mobile signal 80%",
    "network-mobile-100": "Mobile signal 100%",
    "battery-caution": "Critical battery", "battery-caution-charging": "Critical battery (charging)",
    "battery-empty": "Empty battery", "battery-empty-charging": "Empty battery (charging)",
    "input-mouse-click-middle": "Middle click", "input-mouse-click-right": "Right click",
    "media-seek-backward": "Rewind", "media-seek-forward": "Fast forward",
    "call-start": "Start call", "hands-free": "Hands-free",
    "tag-people": "Tag people", "view-presentation": "Presentation",
    "preferences-desktop-screensaver": "Screen saver", "dialog-input-devices": "Input devices",
    "mail-message-new-list": "New mailing list message",
    "tools-report-bug": "Report a bug", "window-pin": "Pin window",
    "media-skip-forward": "Next track", "media-skip-backward": "Previous track",
    "dialog-password": "Password", "dialog-information": "Information",
    "temperature-normal": "Temperature", "camera-on-symbolic": "Camera active",
    "anydesk": "AnyDesk", "comfyui": "ComfyUI", "digikam": "digiKam",
    "goverlay": "GOverlay", "handbrake": "HandBrake", "opendeck": "OpenDeck",
    "keepassxc": "KeePassXC", "keepassxc-locked": "KeePassXC (locked)",
    "kew": "kew", "koboldcpp": "KoboldCpp",
    "net.davidotek.pupgui2": "ProtonUp-Qt",
    "steam_icon_250820": "SteamVR",
    "UnrealEngine": "Unreal Engine",
    "utilities-tweak-tool": "System Settings",
    "filezilla": "FileZilla", "knotes": "KNotes", "kwin": "KWin", "kwrite": "KWrite",
    "kde-frameworks": "KDE Frameworks", "org.kde.kontact": "Kontact",
    "org.kde.plasma.pager": "Desktop pager", "rustdesk": "RustDesk",
    "showfoto": "Showfoto", "sillytavern": "SillyTavern",
    "sillytavern-tavern": "SillyTavern · Tavern", "t3code-nightly": "T3 Code Nightly",
    "zen-browser-classic": "Zen Browser · Classic",
    "zen-browser-graphite": "Zen Browser · Graphite",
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
    original, blobs = set(), set()
    for entry in git("ls-tree", "-rz", ancestor, "--", str(THEME)).split("\0"):
        if entry:
            metadata, name = entry.split("\t", 1)
            original.add(name)
            blobs.add(metadata.split()[2])
    files = git("ls-files", "-zco", "--exclude-standard", "--", str(THEME))
    changed = git("diff", "--name-only", "-z", "--diff-filter=MT", ancestor, "--", str(THEME))
    artwork = {name for name in changed.split("\0") if name and not (ROOT / name).is_symlink()}
    # A former alias can now hold an unchanged upstream drawing moved from another name.
    artwork = {name for name in artwork if git("hash-object", name).strip() not in blobs}
    for name in sorted((set(files.split("\0")) - original) | artwork):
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
                   "mimetypes": "File types",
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
        if path.stem.startswith("pixora-dusk-folder"):
            section = "Pixora Dusk folders"
            label = path.stem.removeprefix("pixora-dusk-folder-").replace("-", " ").title()
            if path.stem == "pixora-dusk-folder":
                label = "Folder"
        elif path.stem.startswith(("pixora-dusk-drive-", "pixora-dusk-emblem-")):
            section = "Pixora Dusk drives"
            label = path.stem.removeprefix("pixora-dusk-").replace("-", " ").title()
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


def replace_block(text, key, content):
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise ValueError(f"Expected one ordered pair of {key} markers in the gallery document")
    return text.split(start)[0] + start + "\n\n" + content + "\n\n" + end + text.split(end)[1]


def kde_gallery():
    """Use the guide's headings, alt text and image order as the catalog."""
    directory = ROOT / "kde"
    groups = {"Desktop": []}
    seen = set()
    heading = "Desktop"
    for line in (directory / "README.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
            continue
        if not line.startswith("!["):
            continue
        image = re.fullmatch(r"!\[([^\]]+)\]\(([\w.-]+\.png)\)", line)
        if not image:
            raise ValueError(f"Expected ![Description](name.png) in kde/README.md: {line}")
        alt, name = image.groups()
        if name in seen:
            raise ValueError(f"Repeated preview in kde/README.md: {name}")
        if not (directory / name).is_file():
            raise ValueError(f"Missing preview: kde/{name}")
        seen.add(name)
        groups.setdefault(heading, []).append((alt, quote(name)))

    if not groups["Desktop"]:
        raise ValueError("Add a preview before the first section of kde/README.md")
    missing = sorted(p.name for p in directory.glob("*.png") if p.name not in seen)
    if missing:
        raise ValueError("Add previews to kde/README.md: " + ", ".join(missing))

    alt, hero = groups["Desktop"][0]
    feature = "\n".join([
        f"[![{alt}](kde/{hero})](kde/GALLERY.md)", "",
        f"[Explore all {len(seen)} previews](kde/GALLERY.md) · "
        "[Theme guide](kde/README.md) · [Install Pixora Dusk](kde/README.md#installation)",
    ])
    lines = ["<!-- Generated by scripts/update-readme.py from kde/README.md -->", "",
             "# Pixora Dusk · Screenshot gallery", "",
             "[Theme guide](README.md) · [Installation](README.md#installation) · "
             "[Icon gallery](../ICONS.md)", "",
             "Open an image at full size or follow a section link for setup details. "
             "The previews use sample windows, notifications and sensor readings."]
    for title, images in groups.items():
        anchor = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
        target = "README.md" if title == "Desktop" else f"README.md#{anchor}"
        lines.extend(["", f"## [{title}]({target})"])
        for alt, url in images:
            lines.extend(["", f"[![{alt}]({url})]({url})"])
    return feature, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/upstream-icons", help="Upstream branch or revision")
    parser.add_argument("--check", action="store_true", help="Check both galleries without writing files")
    parser.add_argument("--kde-only", action="store_true", help="Skip the Git-based icon gallery")
    args = parser.parse_args()
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    updates = {}
    try:
        if not args.kde_only:
            icons = ROOT / "ICONS.md"
            updates[icons] = replace_block(icons.read_text(encoding="utf-8"), "gallery", gallery(additions(args.base)))
        if args.kde_only or (ROOT / "kde").exists() or "<!-- dusk:" in text:
            feature, page = kde_gallery()
            text = replace_block(text, "dusk", feature)
            updates[ROOT / "kde/GALLERY.md"] = page
        updates[readme] = text
    except subprocess.CalledProcessError:
        parser.error("Check the Git history and --base reference. Fetch the base branch and its history.")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    changed = [path for path, content in updates.items()
               if not path.exists() or path.read_text(encoding="utf-8") != content]
    if changed and args.check:
        names = ", ".join(str(path.relative_to(ROOT)) for path in changed)
        parser.exit(1, f"Out of date: {names}. Run python3 scripts/update-readme.py\n")
    for path in changed:
        path.write_text(updates[path], encoding="utf-8")


if __name__ == "__main__":
    main()
