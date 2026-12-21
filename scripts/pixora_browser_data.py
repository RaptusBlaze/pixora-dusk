"""Read Pixora artwork and XDG launchers. Never execute a launcher's commands."""
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
from urllib.parse import urlencode

import pixora_runtime as runtime
import pixora_theme as theme


@dataclass(frozen=True)
class Icon:
    id: str
    path: Path
    aliases: tuple

    @property
    def name(self):
        return self.path.stem

    @property
    def category(self):
        return self.path.parent.name


def catalog():
    """Group aliases by the artwork they actually resolve to."""
    base = (theme.ROOT / "pixora/scalable").resolve()
    groups = {}
    for path in sorted(base.glob("*/*.svg")):
        try:
            target = path.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if not target.is_file() or target.suffix != ".svg" or not target.is_relative_to(base):
            continue
        aliases = groups.setdefault(target, set())
        if path.stem != target.stem:
            aliases.add(path.stem)
    return [Icon(p.relative_to(base).with_suffix("").as_posix(), p, tuple(sorted(names)))
            for p, names in sorted(groups.items(), key=lambda pair: pair[0].stem.casefold())]


@dataclass(frozen=True)
class Application:
    id: str
    name: str
    icon: str
    path: Path
    status: str
    artwork: str | None
    startup_wm_class: str
    available: bool

    @property
    def can_assign(self):
        return self.available and self.status != "changed"


def _unescape(value):
    return re.sub(r"\\([snrt\\])", lambda m: {"s": " ", "n": "\n", "r": "\r", "t": "\t", "\\": "\\"}[m[1]], value)


def _language_keys():
    locale = next((os.environ[k] for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
                   if os.environ.get(k)), "")
    for entry in locale.split(":"):
        lang = entry.split(".")[0].split("@")[0]
        if lang:
            yield f"[{lang}]"
            yield f"[{lang.split('_')[0]}]"
    yield ""


def _entry(text):
    """Keep offsets so that comments, actions, translations and line endings survive."""
    lines = text.splitlines(keepends=True)
    in_group = False
    values, offsets = {}, {}
    start = None
    for i, line in enumerate(lines):
        raw = line.strip()
        if raw.startswith("["):
            in_group = raw == "[Desktop Entry]"
            if in_group:
                if start is not None:
                    raise ValueError("Duplicate Desktop Entry")
                start = i
        elif in_group and not raw.startswith("#") and "=" in raw:
            key, value = raw.split("=", 1)
            key = key.strip()
            if key in offsets and (key == "Icon" or key.startswith("Icon[")):
                raise ValueError("Duplicate Icon")
            values[key] = _unescape(value.strip())
            offsets[key] = i
    return lines, values, offsets, start


def _with_icon(text, icon):
    lines, values, offsets, start = _entry(text)
    if start is None or values.get("Type") != "Application" or not str(icon).isprintable():
        raise ValueError(str(icon))
    # A launcher may specify locale-dependent icons. Leave action icons alone.
    value = str(icon).replace("\\", "\\\\")
    for key, index in offsets.items():
        if key == "Icon" or key.startswith("Icon["):
            original = lines[index]
            lines[index] = key + "=" + value + original[len(original.rstrip("\r\n")):]
    if "Icon" not in offsets:
        end = "\r\n" if lines[start].endswith("\r\n") else "\n"
        lines.insert(start + 1, f"Icon={value}{end}")
    return "".join(lines)


def _launchers():
    search = (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    roots = [theme.DATA] + [Path(path) for path in search if path.startswith("/")]
    seen = set()
    for root in dict.fromkeys(roots):
        folder = root / "applications"
        for path in sorted(folder.rglob("*.desktop")):
            ident = "-".join(path.relative_to(folder).parts)
            # Hidden user entries also mask the corresponding system entries.
            if ident in seen or not ident.isprintable():
                continue
            seen.add(ident)
            try:
                if not path.is_file() or path.stat().st_size > 1024 * 1024:
                    continue
                text = path.read_bytes().decode("utf-8")
                values = _entry(text)[1]
            except (OSError, ValueError):
                continue
            if (values.get("Type") != "Application" or values.get("Hidden") == "true"
                    or values.get("NoDisplay") == "true"
                    or ("OnlyShowIn" in values and "KDE" not in values["OnlyShowIn"].split(";"))
                    or "KDE" in values.get("NotShowIn", "").split(";")):
                continue
            yield ident, path, text, values


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _paths(ident):
    # Neither a desktop file nor an imported profile controls these filenames.
    token = _sha(ident.encode())
    return (theme.DATA / "pixora/launcher-icons" / (token + ".svg"),
            theme.STATE / "launcher-icons" / (token + ".json"))


def _safe(path, root):
    base = root.resolve()
    return (not path.is_symlink() and path.parent.resolve() == base / path.relative_to(root).parent
            and not base.is_relative_to(theme.ROOT) and not base.is_relative_to("/usr")
            and not base.is_relative_to("/etc"))


def _record(path):
    if not path.is_file() or path.is_symlink():
        return {}
    try:
        record = json.loads(path.read_text())
        return record if isinstance(record, dict) else {}
    except (OSError, ValueError):
        return {}


def applications(icons=None):
    """Match launcher Icon= values, including aliases, without resolving the user's current theme."""
    icons = catalog() if icons is None else icons
    lookup = {}
    for icon in sorted(icons, key=lambda i: i.category != "apps"):
        for name in (icon.name, *icon.aliases):
            lookup.setdefault(name, icon.id)
    locales = tuple(_language_keys())
    result = []
    for ident, path, text, values in _launchers():
        title = next((values["Name" + k] for k in locales if "Name" + k in values), ident)
        name = next((values["Icon" + k] for k in locales if "Icon" + k in values), "")
        artwork = lookup.get(name)
        status = "absolute" if name.startswith("/") else "covered" if artwork else "missing"
        image, receipt = _paths(ident)
        if receipt.exists() or receipt.is_symlink():
            record = _record(receipt)
            try:
                matches = (record.get("path") == str(path) and not path.is_symlink()
                           and record.get("launcher") == _sha(text.encode()) and name == str(image)
                           and isinstance(record.get("artwork"), str) and image.is_file()
                           and not image.is_symlink() and record.get("svg") == _sha(image.read_bytes()))
            except OSError:
                matches = False
            status = "assigned" if matches else "changed"
            if matches:
                artwork = record["artwork"]
        # A local copy can outlive the executable. Keep a verified assignment
        # visible for undo so it cannot hide a later system launcher forever.
        available = not values.get("TryExec") or bool(shutil.which(values["TryExec"]))
        if available or status == "assigned":
            result.append(Application(ident, title, name, path, status, artwork,
                                      values.get("StartupWMClass", ""), available))
    return sorted(result, key=lambda app: (app.name.casefold(), app.id))


def assignments():
    """Portable profile values contain no paths, commands or launcher contents."""
    return {app.id: app.artwork for app in applications() if app.available and app.status == "assigned"}


def report(app):
    """Show the exact draft before opening it. Never send local icon paths."""
    def field(value):
        return " ".join(value.rsplit("/", 1)[-1].split())[:150]

    name = field(app.name)
    body = (f"**Application**\n{name}\n\n**Icon name**\nIcon={field(app.icon)}\n"
            f"StartupWMClass={field(app.startup_wm_class)}\n\n**Reference or screenshot**\n")
    query = urlencode({"template": "icon.md", "title": f"Icon request · {name}", "body": body})
    return body, "https://github.com/RaptusBlaze/pixora-dusk/issues/new?" + query


@dataclass(frozen=True)
class _File:
    content: bytes
    mode: int = 0o644


@dataclass(frozen=True)
class _Edit:
    path: Path
    old: _File | None
    new: _File | None


@dataclass(frozen=True)
class Change:
    id: str
    name: str
    path: Path
    before: str
    after: str
    key: str | None
    edits: tuple = field(repr=False)


def _read(path):
    if path.is_symlink():
        raise ValueError(str(path))
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(str(path))
    return _File(path.read_bytes(), stat.S_IMODE(path.stat().st_mode))


def _plan(app, icon):
    image, receipt = _paths(app.id)
    folder = theme.DATA / "applications"
    local = app.path.is_relative_to(folder)
    target = app.path if local else folder / app.id
    for path, root in ((target, theme.DATA), (image, theme.DATA), (receipt, theme.STATE)):
        if not _safe(path, root):
            raise ValueError(str(path))
    old, old_svg, saved = map(_read, (target, image, receipt))
    if (app.status == "changed" or (icon and not app.available)
            or local != bool(old) or bool(old_svg) != bool(saved)):
        raise ValueError(str(target))
    if bool(saved) != (app.status == "assigned") or (saved and not old):
        raise ValueError(str(receipt))
    current = old.content.decode() if local else app.path.read_bytes().decode()
    before = app.icon
    if saved:
        record = _record(receipt)
        if ("original" not in record or not isinstance(record.get("initial"), str)
                or record.get("launcher") != _sha(old.content) or record.get("svg") != _sha(old_svg.content)):
            raise ValueError(str(receipt))
        original = record.get("original")
        if original is not None and (not isinstance(original, str) or _with_icon(original, image) != current):
            raise ValueError(str(receipt))
    else:
        original = current if local else None
        record = dict(original=original, path=str(target), initial=before)
    mode = old.mode if old else 0o644
    if icon:
        svg = _File(icon.path.read_bytes())
        desktop = _File(_with_icon(current, image).encode(), mode)
        record.update(artwork=icon.id, launcher=_sha(desktop.content), svg=_sha(svg.content))
        state = _File(json.dumps(record, ensure_ascii=False).encode(), 0o600)
        edits = (_Edit(image, old_svg, svg), _Edit(receipt, saved, state), _Edit(target, old, desktop))
        after = str(image)
    else:
        if not saved:
            return None
        restored = _File(original.encode(), mode) if original is not None else None
        edits = (_Edit(target, old, restored), _Edit(image, old_svg, None), _Edit(receipt, saved, None))
        after = record["initial"]
    edits = tuple(edit for edit in edits if edit.old != edit.new)
    if edits:
        return Change(app.id, app.name, target, before, after, icon.id if icon else None, edits)


def plan_assignments(mapping):
    """Merge requested desktop ID → icon ID pairs. None explicitly restores a launcher."""
    if not isinstance(mapping, dict) or not all(isinstance(k, str) for k in mapping):
        raise ValueError("Invalid launcher selection")
    if not mapping:
        return ()
    icons = catalog()
    by_id = {i.id: i for i in icons}
    apps = {a.id: a for a in applications(icons)}
    changes = []
    for ident, key in sorted(mapping.items()):
        if ident not in apps or (key is not None and (not isinstance(key, str) or key not in by_id)):
            raise ValueError(ident)
        change = _plan(apps[ident], by_id.get(key))
        if change:
            changes.append(change)
    return tuple(changes)


def _write(path, old, new):
    if _read(path) != old:
        raise RuntimeError(str(path))
    if new is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / "new"
        staged.write_bytes(new.content)
        staged.chmod(new.mode)
        if old is None:
            os.link(staged, path)
        else:
            staged.replace(path)


def apply_assignments(plan):
    """Rebuild the plan at confirmation. Roll back earlier files on a failed write."""
    changes = plan_assignments({change.id: change.key for change in plan})
    if changes != plan:
        raise RuntimeError("The selection changed. Review it again.")
    done = []
    try:
        for change in changes:
            for edit in change.edits:
                _write(edit.path, edit.old, edit.new)
                done.append(edit)
    except (Exception, KeyboardInterrupt):
        for edit in reversed(done):
            _write(edit.path, edit.new, edit.old)
        raise


def refresh_cache():
    try:
        return subprocess.run(["kbuildsycoca6", "--noincremental"], timeout=25, env=runtime.HOST_ENV,
                              capture_output=True).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
