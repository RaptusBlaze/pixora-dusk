"""Move a running single-file manager only after reviewing its new shortcuts."""
from contextlib import contextmanager, suppress
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import shutil
import stat

import pixora_runtime as runtime

STALE = "Die Auswahl hat sich geändert. Vorschau erneut öffnen."
CONFLICT = "Am Ziel liegt bereits eine Datei. Wähle einen anderen Ordner oder behalte den aktuellen Speicherort."
INVALID = "Das AppImage kann hier nicht verschoben werden. Wähle einen anderen Ordner oder behalte den aktuellen Speicherort."


@dataclass(frozen=True)
class Move:
    source: Path
    target: Path
    shortcuts: tuple


def unchanged(path, original):
    current = path.lstat()
    return (os.path.samestat(current, original) and current.st_mode == original.st_mode
            and current.st_size == original.st_size and current.st_mtime_ns == original.st_mtime_ns)


def preview(target, packages):
    from pixora_personal_data import Integration, check_path, managed, service_entries
    from pixora_packages import COMPONENTS, desktop_path
    source = runtime.IMAGE
    original = runtime.IMAGE_STAT
    if not original or not stat.S_ISREG(original.st_mode) or not unchanged(source, original):
        raise RuntimeError(STALE)
    folder = target.parent
    if (original.st_uid != os.getuid() or target.name != source.name or folder.resolve() != folder
            or not os.access(source.parent, os.W_OK) or not os.access(source, os.X_OK)
            or not os.access(folder if folder.exists() else folder.parent, os.W_OK | os.X_OK)
            or any(folder.is_relative_to(packages.destination(n).resolve())
                   for group in COMPONENTS.values() for n in group)):
        raise ValueError(INVALID)
    if os.path.lexists(target):
        raise ValueError(CONFLICT)
    updated = service_entries(target)
    shortcuts = []
    for key, (path, data) in service_entries().items():
        if managed(path, data):
            shortcuts.append(Integration(path, data, updated[key][1]))
        elif path.exists():
            # A local edit or a different launch mode may still depend on
            # this file. Never strand those shortcuts or rewrite them.
            check_path(path)
            content = path.read_bytes()
            if os.fsencode(source) in content or desktop_path(source, command=True).encode() in content:
                raise ValueError("Eine angepasste Verknüpfung verwendet dieses AppImage. Wähle „Nicht verschieben“.")
    return Move(source, target, tuple(shortcuts))


@contextmanager
def stage(move, warnings):
    """Keep the original until the package transaction and menu have committed."""
    from pixora_personal_data import managed, start_watcher, store
    source, target = move.source, move.target
    created = None
    changed = []
    new_folder = not target.parent.exists()
    target.parent.mkdir(exist_ok=True)
    try:
        try:
            os.link(source, target, follow_symlinks=False)
            created = runtime.IMAGE_STAT
        except OSError as exc:
            if exc.errno not in (errno.EXDEV, errno.EOPNOTSUPP, errno.EPERM):
                raise
            with source.open("rb") as src, target.open("xb") as dst:
                created = os.fstat(dst.fileno())
                shutil.copyfileobj(src, dst)
                dst.flush()
                os.fchmod(dst.fileno(), runtime.IMAGE_STAT.st_mode & 0o777)
                os.fsync(dst.fileno())
                created = os.fstat(dst.fileno())
        if not unchanged(source, runtime.IMAGE_STAT) or not unchanged(target, created):
            raise RuntimeError(STALE)
        if not os.access(target, os.X_OK):
            raise ValueError(INVALID)
        for item in move.shortcuts:
            if not managed(item.path, item.before):
                raise RuntimeError(STALE)
            store(item.path, item.after, 0o700)
            changed.append(item)
        yield
    except (Exception, KeyboardInterrupt):
        for item in reversed(changed):
            if managed(item.path, item.after):
                store(item.path, item.before, 0o700)
        if created and os.path.lexists(target) and os.path.samestat(target.lstat(), created):
            target.unlink()
        if new_folder:
            with suppress(OSError):
                target.parent.rmdir()
        raise

    original = runtime.IMAGE_STAT
    runtime.IMAGE, runtime.IMAGE_STAT = target, created
    try:
        if not unchanged(source, original) or not unchanged(target, created):
            raise RuntimeError(STALE)
        source.unlink()
    except (OSError, RuntimeError):
        warnings.append("Die ursprüngliche Datei wurde nicht entfernt.")
    if any(item.path.parent.name == "autostart" for item in changed):
        try:
            start_watcher(replacing=True)
        except OSError:
            warnings.append("Der Zeitplan startet bei der nächsten Anmeldung.")
