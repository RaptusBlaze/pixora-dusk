"""Read-only system checks and explicit hand-offs to the manager's reviewed repairs."""
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import shutil

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit,
                               QMessageBox, QPlainTextEdit, QPushButton, QTreeWidget, QVBoxLayout)

import pixora_browser_data as browser
from pixora_maintenance_data import installed
from pixora_packages import COMPONENTS, ICON_FILES, LAUNCHER, LAUNCHER_ICON, digest
from pixora_progress import progress
from pixora_review import row
from pixora_setup import requirements
import pixora_theme as theme

GROUP = {
    "packages": ("Pakete", "Packages"), "icons": ("Symbole", "Icons"),
    "apps": ("Anwendungen", "Applications"), "kde": ("System", "System"), "cache": ("Cache", "Cache"),
}
ISSUES = {
    "missing": ("Fehlt", "Missing"), "modified": ("Geändert", "Modified"),
    "broken": ("Defekter Link", "Broken link"), "conflict": ("Konflikt", "Conflict"),
    "unreadable": ("Nicht prüfbar", "Cannot check"),
}
NOTES = {
    "external": ("Unverwaltet", "Unmanaged"), "overlay": ("Lokale Symbole", "Local icons"),
    "assigned": ("Zugewiesen", "Assigned"),
    "absolute": ("Fester Pfad", "Fixed path"), "unmatched": ("Ohne Treffer", "Unmatched"),
    "stale": ("Eventuell veraltet", "Possibly stale"), "unknown": ("Nicht erkannt", "Not detected"),
    "optional": ("Nicht verfügbar", "Unavailable"),
}
STATES = {**ISSUES, **NOTES, "ok": ("In Ordnung", "OK")}
ACTIONS = {"repair": ("Reparatur prüfen …", "Review repair …"),
           "app": ("Im Symbolbrowser öffnen …", "Open in icon browser …"),
           "refresh": ("KDE-Cache aktualisieren …", "Refresh KDE cache …")}
ERRORS = (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError)


@dataclass(frozen=True)
class Finding:
    group: str
    state: str
    title: str
    detail: str
    action: str = ""
    target: str = ""


def _tree(path):
    """Include symlinks themselves, never recurse into redirected subdirectories."""
    yield path
    if not path.is_dir() or path.is_symlink():
        return
    for root, dirs, files in os.walk(path, followlinks=False):
        for name in sorted(dirs + files):
            yield Path(root, name)


def _paths(title, paths):
    extra = f"\n+ {len(paths) - 25}" if len(paths) > 25 else ""
    return f"{title} · {len(paths)}\n" + "\n".join(map(str, paths[:25])) + extra


def _stamp(path):
    return datetime.fromtimestamp(path.stat().st_mtime).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def _contents(root, files):
    return {p.relative_to(root): digest(p) for p in files if p.is_symlink() or p.is_file()}


def _icon_checks(path, files, changed, en):
    """An incomplete local overlay is intentional in many installations."""
    icons = [p for p in files if p.suffix.lower() in (".png", ".svg", ".xpm")]
    if not (path / "index.theme").is_file():
        overrides = icons
    else:
        overrides = [p for p in icons if p in changed]
    if overrides:
        title = ("Diese lokalen Symbole können Systemdateien überlagern.",
                 "These local icons may override system icons.")[en]
        yield Finding("icons", "overlay", path.name, _paths(title, overrides))
    cache = path / "icon-theme.cache"
    if cache.is_file() and icons:
        newest = max(icons, key=lambda p: p.lstat().st_mtime_ns)
        if cache.stat().st_mtime_ns < newest.lstat().st_mtime_ns:
            yield Finding("cache", "stale", f"{path.name} · icon-theme.cache",
                          ("Das Design enthält neuere Symbole. Der Paketmanager des Designs verwaltet diesen Cache.",
                           "The theme contains newer icons. The theme's installer manages this cache.")[en] +
                          f"\n{_stamp(cache)} · {cache}\n{newest}")


def _package(packages, name, component, selected, en, newest):
    path = packages.destination(name)
    if not packages.safe_parent(name, path):
        yield Finding("packages", "conflict", name, str(path))
        return
    tracked = name in packages.entries
    present = os.path.lexists(path)
    if not tracked and not selected and not present:
        return
    if tracked and not packages.managed(name, path):
        yield Finding("packages", "conflict", name, str(path))
        return
    detail = str(path)
    action = ""
    baseline = None
    if not present:
        state = "missing"
    elif not tracked:
        state = "external"
        detail += "\n" + ("Keine Pixora-Installationsdaten. Bleibt unverändert.",
                          "No Pixora install record. Left in place.")[en]
    else:
        actual = digest(path)
        expected = packages.entries[name]["digest"]
        state = "ok" if actual == expected else "modified"
        if state == "modified":
            detail += "\n" + ("Installiert", "Recorded")[en] + f" · {expected}"
            detail += "\n" + ("Jetzt", "Current")[en] + f" · {actual}"
            # Only compare individual files with the manager's copy for that exact build.
            if (not path.is_symlink() and path.is_dir() and packages.asset(name).is_dir()
                    and digest(packages.asset(name)) == expected):
                baseline = packages.asset(name)
    if component and state in ("missing", "modified"):
        item = packages.inspect(name, copy_icon=name in ICON_FILES)
        if item.action in ("add", "replace"):
            action = "repair"
            detail += "\n" + ("Vor dem Ersetzen werden die vorhandenen Dateien gesichert.",
                              "Existing files are backed up before replacement.")[en]
        else:
            detail += "\n" + ("Keine automatische Reparatur für diesen Pfad.",
                              "No automatic repair for this path.")[en]
    if present:
        files = list(_tree(path))
        changed = set()
        if baseline:
            original = _contents(baseline, _tree(baseline))
            local = _contents(path, files)
            changed = {path / p for p in local if local[p] != original.get(p)}
            missing = sorted(path / p for p in original.keys() - local.keys())
            if changed:
                detail += "\n" + _paths(("Geändert oder hinzugefügt", "Changed or added")[en], sorted(changed))
            if missing:
                detail += "\n" + _paths(("Fehlende Dateien", "Missing files")[en], missing)
        broken = [p for p in files if p.is_symlink() and not p.exists()]
        if broken:
            state = "broken"
            detail = _paths(("Defekte Links", "Broken links")[en], broken) + "\n" + detail
        if name in ICON_FILES:
            yield from _icon_checks(path, files, changed, en)
            for p in files:
                if p.suffix.lower() in (".svg", ".png", ".xpm", ".theme"):
                    newest.append((p.lstat().st_mtime_ns, p))
    yield Finding("packages", state, name, detail, action, component or "")


def _packages(en, newest):
    packages = theme.packages()
    if not isinstance(packages.entries, dict):
        raise ValueError(str(packages.receipt))
    chosen = installed(packages)
    # Shared assets belong to just one row, preferably for the selected component.
    known = {asset: key for key, names in COMPONENTS.items() for asset in names}
    selected = {asset: key for key in chosen for asset in COMPONENTS[key]}
    known.update(selected)
    known[LAUNCHER] = None
    known[LAUNCHER_ICON] = None
    for name, key in known.items():
        if name not in packages.entries and name not in selected and name not in ICON_FILES:
            continue
        try:
            yield from _package(packages, name, key, name in selected, en, newest)
        except ERRORS as exc:
            yield Finding("packages", "unreadable", name, str(exc))
    missing = requirements(chosen)
    if "mime" in chosen and not shutil.which("update-mime-database"):
        missing.append("update-mime-database")
    return missing


def _caches(apps, newest, en):
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache")
    icon = cache / "icon-cache.kcache"
    if newest and icon.is_file():
        stamp, path = max(newest)
        if icon.stat().st_mtime_ns < stamp:
            yield Finding("cache", "stale", icon.name,
                          ("Neuere Pixora-Symbole gefunden. Bei Darstellungsfehlern erneut anmelden.",
                           "Newer Pixora icons found. If icons look wrong, sign out and back in.")[en] +
                          f"\n{_stamp(icon)} · {icon}\n{path}")
    # KDE keeps different application caches for different locales and XDG search paths.
    db = max((p for p in cache.glob("ksycoca6*") if p.is_file() and not p.is_symlink()),
             key=lambda p: p.stat().st_mtime_ns, default=None)
    latest = max((a.path for a in apps if a.path.is_file()), key=lambda p: p.stat().st_mtime_ns, default=None)
    detail = ("KDE-Anwendungsdatenbank. Der Neuaufbau ändert keine Symbolthemen.",
              "KDE application database. Rebuilding it leaves icon themes untouched.")[en]
    state = "unknown"
    if db:
        state = "ok"
        detail += f"\n{_stamp(db)} · {db}"
        if latest and latest.stat().st_mtime_ns > db.stat().st_mtime_ns:
            state = "stale"
            detail += f"\n{_stamp(latest)} · {latest}"
    else:
        detail += f"\n{cache}/ksycoca6*"
    action = "refresh" if shutil.which("kbuildsycoca6") else ""
    yield Finding("cache", state, ("Anwendungen", "Applications")[en], detail, action)


def scan(en=False):
    """Gather evidence locally. No cache invalidation or session writes during a scan."""
    desktop = os.getenv("XDG_CURRENT_DESKTOP", "")
    version = os.getenv("KDE_SESSION_VERSION", "")
    session = version == "6" or ("KDE" in desktop.split(":") and not version)
    yield Finding("kde", "ok" if session else "unknown", "KDE Plasma",
                  f"XDG_CURRENT_DESKTOP={desktop or '—'}\nKDE_SESSION_VERSION={version or '—'}")
    newest = []
    missing = []
    try:
        missing = yield from _packages(en, newest)
    except ERRORS as exc:
        yield Finding("packages", "unreadable", "Pixora", str(exc))
    for tool in sorted(set(missing) | {"kreadconfig6", "kwriteconfig6", "kiconfinder6", "kbuildsycoca6"}):
        if tool in missing:
            yield Finding("kde", "missing", tool,
                          ("Für eine installierte Komponente erforderlich. Über die Distribution installieren.",
                           "Required by an installed component. Install it through your distribution.")[en])
            continue
        path = shutil.which(tool)
        yield Finding("kde", "ok" if path else "optional", tool,
                      path or ("Für KDE-Funktionen über die Distribution installieren.",
                               "Install through your distribution to use KDE features.")[en])
    apps = []
    try:
        apps = browser.applications()
        for app in apps:
            state = {"changed": "conflict", "absolute": "absolute", "missing": "unmatched",
                     "assigned": "assigned"}.get(app.status)
            if state:
                detail = f"{app.path}\nIcon={app.icon or '—'}"
                if state == "assigned":
                    detail = f"{app.artwork}\n{detail}"
                yield Finding("apps", state, app.name, detail, "app", app.id)
        covered = sum(a.status in ("assigned", "covered") for a in apps)
        yield Finding("apps", "ok", ("Symbolabgleich", "Icon coverage")[en],
                      (f"{covered} von {len(apps)} Startern mit Pixora-Symbol.",
                       f"{covered} of {len(apps)} launchers have a Pixora icon.")[en])
    except ERRORS as exc:
        yield Finding("apps", "unreadable", "XDG", str(exc))
    try:
        yield from _caches(apps, newest, en)
    except ERRORS as exc:
        yield Finding("cache", "unreadable", "KDE", str(exc))


class Diagnostics(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.english = parent.english
        self.preview = parent.preview
        en = self.english
        self.setWindowTitle(("Systemprüfung", "System check")[en])
        self.resize(880, 610)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        title = QLabel(self.windowTitle())
        title.setObjectName("title")
        heading.addWidget(title)
        heading.addStretch()
        self.summary = QLabel()
        self.summary.setObjectName("note")
        heading.addWidget(self.summary)
        layout.addLayout(heading)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setStyleSheet("QLineEdit {background:#191621;border:1px solid #625565;border-radius:4px;padding:8px}")
        self.search.setPlaceholderText(("Komponente, Anwendung oder Pfad suchen …",
                                        "Search components, applications or paths …")[en])
        self.search.setClearButtonEnabled(True)
        filters.addWidget(self.search, 1)
        self.group = QComboBox()
        self.group.addItem(("Alle Bereiche", "All sections")[en], "")
        for key, text in GROUP.items():
            self.group.addItem(text[en], key)
        filters.addWidget(self.group)
        layout.addLayout(filters)
        self.table = QTreeWidget()
        self.table.setRootIsDecorated(False)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.setHeaderLabels(("Status", "Bereich", "Prüfung") if not en else ("Status", "Section", "Check"))
        self.table.setColumnWidth(0, 174)
        self.table.setColumnWidth(1, 150)
        layout.addWidget(self.table, 1)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMaximumHeight(115)
        self.detail.setStyleSheet("QPlainTextEdit {background:#2d2936;border:1px solid #494058;border-radius:4px;padding:6px}")
        layout.addWidget(self.detail)
        self.note = QLabel()
        self.note.setTextFormat(Qt.PlainText)
        self.note.setObjectName("status")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        buttons = QHBoxLayout()
        again = QPushButton(("Erneut prüfen", "Check again")[en])
        self.action = QPushButton()
        self.action.setObjectName("apply")
        close = QPushButton(("Schließen", "Close")[en])
        for widget, slot in ((again, self.recheck), (self.action, self.run_action), (close, self.reject)):
            widget.setAutoDefault(False)
            widget.clicked.connect(slot)
            buttons.addWidget(widget)
        buttons.insertStretch(1)
        layout.addLayout(buttons)
        self.search.textChanged.connect(self.filter)
        self.group.currentIndexChanged.connect(self.filter)
        self.table.currentItemChanged.connect(self.select)
        self.recheck()

    def recheck(self):
        en = self.english
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            self.findings = sorted(scan(en), key=lambda f: (f.state not in ISSUES, f.state == "ok", f.group))
        finally:
            QApplication.restoreOverrideCursor()
        issues = sum(f.state in ISSUES for f in self.findings)
        notes = sum(f.state in NOTES for f in self.findings)
        checked = len(self.findings) - issues - notes
        self.summary.setText((f"Probleme · {issues}     Hinweise · {notes}     In Ordnung · {checked}",
                              f"Issues · {issues}     Notes · {notes}     OK · {checked}")[en])
        self.note.setText(("Die Prüfung liest nur Daten. Jede Änderung wird einzeln bestätigt.",
                           "The check is read-only. You confirm each change separately.")[en])
        self.filter()

    def filter(self):
        en = self.english
        self.table.clear()
        group = self.group.currentData()
        term = self.search.text().strip().casefold()
        for index, finding in enumerate(self.findings):
            if group and group != finding.group:
                continue
            texts = (STATES[finding.state][en], GROUP[finding.group][en], finding.title)
            if term and term not in " ".join((*texts, finding.detail)).casefold():
                continue
            item = row(self.table, *texts)
            item.setData(0, Qt.UserRole, index)
            color = "#ff907e" if finding.state in ISSUES else "#ffda92" if finding.state in NOTES else "#8ed9c1"
            item.setForeground(0, QColor(color))
        self.table.setCurrentItem(self.table.topLevelItem(0))
        self.select()

    def current(self):
        item = self.table.currentItem()
        return self.findings[item.data(0, Qt.UserRole)] if item else None

    def select(self):
        finding = self.current()
        self.detail.setPlainText(finding.detail if finding else ("Keine Treffer", "No matches")[self.english])
        action = finding.action if finding else ""
        self.action.setVisible(bool(action))
        self.action.setEnabled(not self.preview or action == "app")
        if action:
            self.action.setText(ACTIONS[action][self.english])

    def run_action(self):
        finding = self.current()
        if not finding or not finding.action:
            return
        en = self.english
        if finding.action == "app":
            from pixora_browser import Browser
            Browser(self, desktop_id=finding.target).exec()
            self.recheck()
        elif self.preview:
            return
        elif finding.action == "repair":
            from pixora_maintenance import review_component
            if review_component(self.parent(), (finding.target,), "repair"):
                self.recheck()
                self.note.setText(("Reparatur abgeschlossen. System erneut geprüft.",
                                   "Repair finished. System checked again.")[en])
        elif finding.action == "refresh":
            prompt = QMessageBox(self)
            prompt.setWindowTitle(ACTIONS["refresh"][en])
            prompt.setTextFormat(Qt.PlainText)
            prompt.setText(("KDE-Anwendungsdatenbank für dein Konto neu aufbauen? Deine Einstellungen bleiben erhalten.",
                            "Rebuild the KDE application database for your account? Your settings are preserved.")[en] +
                           "\n\nkbuildsycoca6 --noincremental")
            prompt.setStandardButtons(QMessageBox.Cancel | QMessageBox.Ok)
            prompt.setDefaultButton(QMessageBox.Cancel)
            if prompt.exec() == QMessageBox.Ok:
                with progress(self) as report:
                    report(0, 0, "prepare", "kbuildsycoca6")
                    refreshed = browser.refresh_cache()
                self.recheck()
                self.note.setText(("KDE-Cache aktualisiert. System erneut geprüft.",
                                   "KDE cache refreshed. System checked again.")[en] if refreshed else
                                  ("KDE-Cache konnte nicht aktualisiert werden.",
                                   "Could not refresh the KDE cache.")[en])
