"""Dolphin's local directory color command. Keep unrelated .directory keys intact."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

import folder_colors
import pixora_theme as theme
from pixora_packages import desktop_path

COLORS = {
    "blue": ("#4d9be6", "Blue", "Blau"),
    "mint": ("#30e1b9", "Mint", "Minze"),
    "gold": ("#fbb954", "Gold", "Gold"),
    "pink": ("#f04f78", "Pink", "Pink"),
    "purple": ("#905ea9", "Purple", "Violett"),
}


def service_menu():
    actions = [*COLORS, "reset"]
    script = desktop_path(Path(__file__).resolve(), command=True)
    text = f"""[Desktop Entry]
Type=Service
X-KDE-ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
X-KDE-Protocol=file
X-KDE-RequiredNumberOfUrls=1
X-KDE-MaxNumberOfUrls=1
X-KDE-Submenu=Pixora folder color
X-KDE-Submenu[de]=Pixora-Ordnerfarbe
Icon=folder
Actions={';'.join(actions)};
"""
    for name in actions:
        _, en, de = COLORS.get(name, ("", "Restore previous icon", "Vorheriges Symbol wiederherstellen"))
        text += f"""
[Desktop Action {name}]
Name={en}
Name[de]={de}
Icon={"edit-undo" if name == "reset" else "folder"}
Exec=python3 -B "{script}" --folder {name} %f
"""
    return text.encode()


def icon_data(key):
    return folder_colors.render(folder_colors.SOURCE / "scalable/places/folder.svg", COLORS[key][0], "#ffffff")


def destination(root, relative):
    dest = root / relative
    if (dest.is_symlink() or dest.parent.resolve() != root.resolve() / relative.parent
            or dest.resolve().is_relative_to(theme.ROOT)):
        raise ValueError(str(dest))
    return dest


def store(path, content, mode=0o600):
    if content is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(content)
        staged.chmod(mode)
        staged.replace(path)


def _icon_line(data):
    lines = data.splitlines(keepends=True)
    group = icon = None
    active = False
    for i, line in enumerate(lines):
        value = line.strip()
        if value.startswith(b"["):
            active = value == b"[Desktop Entry]"
            if active:
                if group is not None:
                    raise ValueError(".directory · Desktop Entry")
                group = i
        elif active:
            key = value.partition(b"=")[0].strip()
            if key.startswith(b"Icon[") or (key == b"Icon" and icon is not None):
                raise ValueError(".directory · Icon")
            if key == b"Icon":
                icon = i
    return lines, group, icon


def _set_icon(data, replacement):
    lines, group, index = _icon_line(data)
    if index is not None:
        old = lines[index]
        lines[index] = replacement + old[len(old.rstrip(b"\r\n")):]
    elif group is not None:
        if not lines[group].endswith(b"\n"):
            lines[group] += b"\n"
        lines.insert(group + 1, replacement + b"\n")
    else:
        lines[0:0] = [b"[Desktop Entry]\n", replacement + b"\n"]
    return b"".join(lines)


def _restore(current, original, expected):
    lines, group, index = _icon_line(current)
    if index is None or lines[index].rstrip(b"\r\n") != expected:
        raise RuntimeError(".directory · Icon")
    if _set_icon(original or b"", expected) == current:
        return original
    # Dolphin may have saved new view options since the color was assigned.
    old, old_group, old_icon = _icon_line(original or b"")
    if old_icon is not None:
        lines[index] = old[old_icon].rstrip(b"\r\n") + b"\n"
    else:
        lines.pop(index)
        if old_group is None and (len(lines) == group + 1 or lines[group + 1].startswith(b"[")):
            lines.pop(group)
    return b"".join(lines)


def change_folder(folder, key):
    """Only modify the selected user's local directory after a direct menu action."""
    if (not folder.is_absolute() or folder.is_symlink() or not folder.is_dir()
            or folder.stat().st_uid != os.getuid() or folder.resolve().is_relative_to(theme.ROOT)):
        raise ValueError(str(folder))
    path = folder / ".directory"
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_size > 1024 * 1024
            or path.stat().st_nlink != 1 or path.stat().st_uid != os.getuid())):
        raise ValueError(str(path))
    data = path.read_bytes() if path.exists() else None
    mode = stat.S_IMODE(path.stat().st_mode) & 0o777 if data is not None else 0o644
    token = hashlib.sha256(os.fsencode(folder.resolve())).hexdigest()
    backup = destination(theme.STATE, Path("folder-icons", token + ".json"))
    original = data
    saved = backup.read_bytes() if backup.exists() else None
    if saved is not None:
        record = json.loads(saved)
        if (not isinstance(record, dict) or record.keys() != {"original", "expected"}
                or not isinstance(record["expected"], str)
                or not isinstance(record["original"], (str, type(None)))):
            raise ValueError(str(backup))
        original = record["original"].encode() if record["original"] is not None else None
        restored = _restore(data or b"", original, record["expected"].encode())
    if key == "reset":
        if saved is None:
            return
        target, snapshot = restored, None
    else:
        svg = icon_data(key)
        name = f"folder-{hashlib.sha256(svg).hexdigest()[:16]}.svg"
        artwork = destination(theme.DATA, Path("pixora/folder-icons", name))
        if not str(artwork).isprintable() or "\\" in str(artwork):
            raise ValueError(str(artwork))
        if artwork.exists() and artwork.read_bytes() != svg:
            raise RuntimeError(str(artwork))
        replacement = f"Icon={artwork}"
        target = _set_icon(data or b"", replacement.encode())
        snapshot = json.dumps(dict(original=None if original is None else original.decode(),
                                   expected=replacement)).encode()
        if not artwork.exists():
            store(artwork, svg)
    if path.is_symlink() or (path.read_bytes() if path.exists() else None) != data:
        raise RuntimeError(str(path))
    store(backup, snapshot)
    try:
        store(path, target, mode)
    except OSError:
        store(backup, saved)
        raise


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--folder":
    try:
        change_folder(Path(sys.argv[3]), sys.argv[2])
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        if shutil.which("kdialog"):
            subprocess.run(["kdialog", "--title", "Pixora", "--error", str(error)])
        raise SystemExit(str(error))
