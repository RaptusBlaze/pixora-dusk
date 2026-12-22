"""On-demand package details, remote updates and verified backup history."""
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

from PySide6.QtCore import QFile, QSignalBlocker, QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QProgressBar, QPushButton, QTextBrowser, QTreeWidget, QVBoxLayout)
from shiboken6 import isValid

import pixora_actions as actions
import pixora_maintenance_data as data
import pixora_runtime as runtime
import pixora_theme as theme
import pixora_updates as updates
from pixora_packages import COMPONENTS, ICON_FILES, ROOT, component_selection
from pixora_progress import progress
from pixora_review import Review, TITLES, conflict_text, name, problem_text, row
from pixora_setup import DESKTOP, EXTRAS, component_icon, requirements, size_text
from pixora_version import display

ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, tarfile.TarError, EOFError)
STATUS = {
    "system": ("Systemweit installiert", "Installed system-wide"),
    "system_only": ("Systemweit installiert", "Installed system-wide"),
    "overlay": ("Eigene Symbole", "Custom icons"),
    "blocked": ("Dateien geschützt", "Files protected"),
    "edited": ("Eigene Änderungen", "Local changes"),
    "missing": ("Voraussetzung fehlt", "Missing requirement"),
    "absent": ("Nicht installiert", "Not installed"),
    "incomplete": ("Unvollständig", "Incomplete"),
    "styles": ("Weitere Stile verfügbar", "More styles available"),
    "online": ("Online-Version", "Online version"),
    "update": ("Update verfügbar", "Update available"),
    "different": ("Lokale Änderungen", "Local differences"),
    "unmanaged": ("Bereits vorhanden", "Already installed"),
    "record": ("Dateien aktuell", "Files up to date"),
    "current": ("Aktuell", "Up to date"),
    "newer": ("Neuere Pixora-Version", "Newer release"),
    "compare": ("Stand vergleichen", "Compare versions"),
    "unknown": ("Version unbekannt", "Unknown version"),
}
PROTECTED = {"blocked", "system", "overlay", "missing"}
COLORS = {"blocked": "#ffda92", "edited": "#ffda92", "missing": "#ffda92", "incomplete": "#ffda92",
          "update": "#8fd3ff", "newer": "#8fd3ff", "current": "#8ed9c1", "record": "#8ed9c1"}


def system_icons(packages):
    roots = [Path(p) for p in (os.getenv("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
             if os.path.isabs(p) and Path(p) != packages.data]
    return all(any((root / name / "index.theme").is_file() for root in roots) for name in ICON_FILES)


def inventory(manager, packages):
    """Fingerprint each installed asset only once, including shared wallpapers."""
    names = dict.fromkeys(n for group in COMPONENTS.values() for n in group)
    by_name = {n: packages.inspect(n, copy_icon=n in ICON_FILES) for n in names}
    manager.versions = {}
    manager.groups = {}
    for key, names in COMPONENTS.items():
        group = [by_name[n] for n in names]
        problems = packages.problems(group)
        needed = problems + requirements((key,))
        present = [i for i in group if i.old]
        builds = list(data.installed_builds(packages, key))
        edited = any(packages.managed(i.name, i.path) and packages.entries[i.name]["digest"] != i.old
                     for i in present)
        versions = sorted(set(map(display, builds)))
        manager.versions[key] = builds
        blocked = [i for i in group if i.action == "blocked"]
        if (key == "icons" and blocked and all(i.reason == "overlay" for i in blocked)
                and not any(i.name in packages.entries for i in group)):
            status = "system" if system_icons(packages) else "overlay"
        elif blocked:
            status = "blocked"
        elif problems:
            status = "missing"
        elif edited:
            status = "edited"
        elif key == "icons" and not present and system_icons(packages):
            status = "system_only"
        elif not present:
            status = "absent"
        elif (key == "kvantum" and len(present) < len(group) and not builds
              and all(i.action == "same" for i in present)):
            status = "styles"
        elif len(present) != len(group):
            status = "incomplete"
        elif any(i.action == "replace" and not packages.online_copy(i) for i in present):
            status = "update" if builds else "different"
        elif any(packages.online_copy(i) for i in group):
            status = "online"
        elif not builds:
            status = "unmanaged"
        elif any(packages.records_version(i) for i in group):
            status = "record"
        else:
            status = "current"
        manager.groups[key] = (status, versions, group, needed)
    manager.local_build = packages.build
    manager.managed_components = data.managed_groups(packages)
    manager.replace_rules = data.can_replace_rules(packages, manager.groups["mime"][2])


def restore_keys(component, saved):
    """Only offer to undo settings recorded for this particular component."""
    if component == "wallpapers":
        return sorted(k for k in saved if k.startswith("screen-"))
    keys = {"kvantum": ("kvantum", "widget"), "plasma": (*actions.ACTIVATION["plasma"], "accent_color"),
            "kitty": ("kitty", "variant"), "p10k": ("p10k",)}.get(component, actions.ACTIVATION.get(component, ()))
    return [k for k in keys if k in saved]


def release_status(status, builds, info):
    """Revision history compares entire releases. Only the archive proves file changes."""
    if not info or status not in ("current", "record", "update", "online", "different"):
        return status
    if not builds:
        return "unmanaged"
    if not any(builds):
        return "unknown"
    changes = [info.since(build) for build in builds]
    if any(changes):
        return "newer"
    if None in changes:
        return "compare"
    return "current"


def component_status(manager, key, info):
    status = release_status(manager.groups[key][0], manager.versions[key], info)
    if key == "lazyvim" and status not in PROTECTED:
        dependency = release_status(manager.groups["nvim"][0], manager.versions["nvim"], info)
        if dependency in PROTECTED or (status in ("record", "current")
                                       and dependency not in ("current", "unmanaged", "online")):
            return dependency
    return status


def protected_items(manager, key):
    return [i for group in component_selection((key,)) for i in manager.groups[group][2] if i.action == "blocked"]


def protection_hint(manager, key, status):
    en = manager.english
    if status == "system":
        return ("Deine eigenen Symbole ergänzen das Systemdesign. Du musst nichts tun.",
                "Your custom icons complement the system theme. No action needed.")[en]
    if status == "overlay":
        return ("Eine vollständige Installation würde deine eigenen Symbole ersetzen. Pixora lässt sie unverändert.",
                "A full installation would replace your custom icons. Pixora will keep them intact.")[en]
    if status == "missing":
        if key == "lazyvim":
            return ("Richte zuerst LazyVim ein. LazyVim muss deine Erweiterungen aus „plugins“ laden.",
                    "Set up LazyVim first. LazyVim needs to load your extensions from “plugins”.")[en]
        return problem_text(manager, manager.groups[key][3][0])
    return conflict_text(protected_items(manager, key)[0], en)


def fill(manager):
    tree, en = manager.inventory, manager.english
    info = manager.available if manager.use_online else None
    selected = tree.currentItem().data(0, Qt.UserRole) if tree.currentItem() else None
    statuses = {key: component_status(manager, key, info) for key in manager.groups}
    if not selected:
        selected = next((k for k in manager.managed_components if statuses[k] in ("newer", "update")),
                        next(iter(manager.managed_components), "icons"))
    tree.clear()
    tree.setHeaderLabels(("Komponente", "Status", "Installierte Version") if not en else
                         ("Component", "Status", "Installed version"))
    for key, (_, versions, group, needed) in manager.groups.items():
        label = versions[0].split(" · ")[0] if versions else "—"
        if len(versions) > 1:
            label = ("Gemischt", "Mixed")[en]
        status = statuses[key]
        entry = row(tree, TITLES[key][en], STATUS[status][en], label)
        entry.setData(0, Qt.UserRole, key)
        icon = (DESKTOP if key in DESKTOP else EXTRAS)[key][0]
        asset = next((ROOT / "pixora/scalable").glob(f"*/{icon}.svg"), None)
        if asset:
            entry.setIcon(0, component_icon(asset, tree.iconSize()))
        entry.setForeground(1, QColor(COLORS.get(status, "#c4b9ce")))
        entry.setToolTip(0, "\n".join(str(i.path) for i in group))
        entry.setToolTip(1, protection_hint(manager, key, status) if status in PROTECTED else
                         "\n".join(manager.translate(i) for i in needed) or STATUS[status][en])
        entry.setToolTip(2, "\n".join(versions) or "—")
        if selected == key:
            tree.setCurrentItem(entry)


def component_action(manager, key):
    en = manager.english
    info = manager.available if manager.use_online else None
    status = component_status(manager, key, info)
    manager.package_action = "online" if info else "update"
    if status in PROTECTED:
        manager.package_action = "details"
        hint = protection_hint(manager, key, status)
        caption = ("Was kann ich tun?", "What can I do?")[en]
        if status in ("system", "overlay") and len(protected_items(manager, key)) == 1:
            manager.package_action = "folder"
            caption = ("Symbolordner öffnen", "Open icon folder")[en]
        elif key == "mime" and not info and manager.replace_rules:
            manager.package_action = "replace_rules"
            hint = ("Du kannst deine eigenen Regeln behalten oder sie durch die lokalen Pixora-Regeln ersetzen.",
                    "Keep your rules or replace them with the local Pixora rules.")[en]
            caption = ("Regeln prüfen …", "Review rules …")[en]
    elif status == "current":
        hint = ("Diese Version ist bereits installiert.", "This version is already installed.")[en]
        caption = STATUS[status][en]
    elif status == "system_only" and not info:
        hint = ("Pixora ist für alle Benutzer installiert. Eine lokale Kopie hätte Vorrang.",
                "Pixora is installed for all users. A local copy would take priority.")[en]
        caption = ("Lokale Kopie installieren …", "Install a local copy …")[en]
    elif info:
        size = size_text(info.size, en)
        hint = (f"Nach dem Download ({size}) siehst du, ob sich Dateien ändern.",
                f"Download the archive ({size}) to see whether any files would change.")[en]
        caption = ("Herunterladen und prüfen …", "Download and review …")[en]
    elif status == "record":
        hint = ("Die Dateien stimmen überein. Du kannst die Versionsangabe aktualisieren.",
                "The files match. You can record the local version.")[en]
        caption = ("Version speichern …", "Record version …")[en]
    elif status == "online":
        hint = ("Die Online-Version bleibt erhalten. Unter „Details“ kannst du die lokale Version neu installieren.",
                "The online version is protected. Open Details to reinstall the local version.")[en]
        caption = STATUS[status][en]
    elif status == "unmanaged":
        hint = ("Die Dateien entsprechen bereits der lokalen Version. Du musst nichts tun.",
                "The files already match the local version. No action needed.")[en]
        caption = STATUS[status][en]
    elif status == "styles":
        extra = ", ".join(i.path.name.removeprefix("Pixora") for i in manager.groups[key][2] if not i.old)
        hint = (f"Deine Stile bleiben erhalten. Du kannst diese Varianten ergänzen · {extra}",
                f"Your styles will be kept. You can add these variants · {extra}")[en]
        caption = ("Stile ergänzen …", "Add styles …")[en]
    elif status in ("edited", "different"):
        hint = ("Du kannst deine Dateien behalten oder sie vor dem Ersetzen sichern lassen.",
                "Keep your files or let Pixora back them up before replacing them.")[en]
        caption = ("Änderungen prüfen …", "Review changes …")[en]
    else:
        hint = ("Prüfe die Änderungen vor der Installation. Ersetzte Dateien werden gesichert.",
                "Review changes before installation. Replaced files are backed up.")[en]
        caption = manager.translate("Lokal installieren …" if status == "absent" else "Lokal aktualisieren …")
    manager.apply.setText(caption)
    available = status != "current" and (bool(info) or status not in ("online", "unmanaged"))
    manager.apply.setEnabled(available)
    manager.apply.setVisible(available)
    manager.details.setVisible(status not in PROTECTED)
    title = TITLES[key][en] + (" + Neovim" if key == "lazyvim" else "")
    manager.note.setText(title + " · " + hint)


def open_folder(parent, item, en):
    path = item.path if item.reason == "overlay" else item.path.parent
    try:
        if (not path.is_symlink() and path.is_dir() and theme.packages().safe_parent(item.name, item.path)
                and QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))):
            return
    except ERRORS:
        pass
    QMessageBox.warning(parent, "Pixora", ("Ordner konnte nicht geöffnet werden.", "Could not open folder.")[en])


def skipped_status(manager, plan, backup):
    skipped = ", ".join(TITLES[k][manager.english] for k in plan.skipped)
    if backup:
        manager.show_status("Update abgeschlossen. Übersprungen · {}. Sicherung in {}", skipped, str(backup))
    else:
        manager.show_status("Update abgeschlossen. Übersprungen · {}", skipped)


def review_component(manager, keys, mode, source=ROOT, build=None, snapshot=None, *, batch=False):
    if manager.preview:
        return False
    try:
        plan = data.rollback(snapshot) if snapshot else data.scope(keys, mode, source, build, batch=batch)
        dialog = Review(manager, plan)
        en = manager.english
        if mode in ("update", "repair", "reinstall"):
            keys = [k for k in component_selection(keys) if k not in plan.skipped]
            origin = channel_name(build["channel"], en) if build else ("Lokal", "Local")[en]
            hint = origin + " · " + display(plan.build)
            if build and any(manager.available.since(b) is None for key in keys for b in manager.versions[key]):
                hint += (" · Diese Version kann älter als die installierte sein.",
                         " · This version may be older than the installed one.")[en]
            dialog.note.setText(hint + "\n" + dialog.note.text())
        title = ", ".join(TITLES[key][en] for key in keys)
        if batch and len(keys) > 1:
            dialog.heading.setText(name("install", en))
        elif title and mode != "replace_rules":
            dialog.heading.setText(title)
        if not dialog.exec():
            return False
        with progress(manager) as report:
            backup = data.apply(plan, report)
        manager.select(manager.forms.currentIndex())
        if plan.skipped:
            skipped_status(manager, plan, backup)
        elif mode == "update" and backup:
            manager.show_status("{} · {} installiert. Sicherung in {}", title, display(plan.build), str(backup))
        elif mode == "update":
            manager.show_status("{} · Version {} gespeichert." if plan.version_only else "{} · {} installiert.",
                                title, display(plan.build))
        elif backup:
            manager.show_status("Sicherung · {}", str(backup))
        else:
            manager.show_status("{} · Abgeschlossen.", title or name(mode, en))
        return True
    except ERRORS as exc:
        QMessageBox.warning(manager, "Pixora", manager.translate(str(exc)))
        return False


def button(layout, text, slot, style=""):
    widget = QPushButton(text)
    widget.setAutoDefault(False)
    widget.setObjectName(style)
    widget.clicked.connect(slot)
    layout.addWidget(widget)
    return widget


class Details(QDialog):
    def __init__(self, manager):
        super().__init__(manager)
        self.resize(800, 432)
        self.key = key = manager.inventory.currentItem().data(0, Qt.UserRole)
        en = manager.english
        self.setWindowTitle("Pixora · " + TITLES[key][en])
        layout = QVBoxLayout(self)
        status, _, group, needed = manager.groups[key]
        effective = component_status(manager, key, None)
        if effective in PROTECTED:
            self.protection(layout, effective)
            return
        summary = QLabel(("Lokale Dateien", "Local files")[en] + " · " + display(manager.local_build) +
                         " · " + STATUS[status][en] + "\n" + str(runtime.IMAGE or ROOT))
        summary.setTextFormat(Qt.PlainText)
        summary.setWordWrap(True)
        layout.addWidget(summary)
        tree = QTreeWidget()
        tree.setRootIsDecorated(False)
        tree.setHeaderLabels(("Status", ("Ziel", "Destination")[en]))
        tree.setColumnWidth(0, 200)
        packages = theme.packages()
        for item in group:
            caption = "Online" if packages.online_copy(item) else name(item.action, en)
            row(tree, caption, str(item.path))
        layout.addWidget(tree)
        if needed:
            note = QLabel()
            note.setTextFormat(Qt.PlainText)
            note.setWordWrap(True)
            note.setText(" · ".join(manager.translate(item) for item in needed))
            layout.addWidget(note)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        button(controls, ("Schließen", "Close")[en], self.reject).setDefault(True)
        controls.addStretch()
        if key in manager.managed_components:
            button(controls, ("Lokal neu installieren …", "Reinstall locally …")[en], lambda: self.run("reinstall"))
            if status in ("incomplete", "edited"):
                button(controls, ("Lokal reparieren …", "Repair locally …")[en], lambda: self.run("repair"))
        if effective not in ("current", "unmanaged", "online"):
            button(controls, ("Lokale Änderungen prüfen …", "Review local changes …")[en], lambda: self.run("update"))

    def protection(self, layout, status):
        manager = self.parent()
        en = manager.english
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        def explain(text, style=""):
            label = QLabel()
            label.setObjectName(style)
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            label.setText(text)
            layout.addWidget(label)

        explain(TITLES[self.key][en], "title")
        explain(protection_hint(manager, self.key, status))
        items = protected_items(manager, self.key)
        takeover = self.key == "mime" and manager.replace_rules
        if takeover:
            explain(("Du kannst deine Regeln behalten. Wenn du die lokalen Pixora-Regeln nutzen möchtest, "
                     "kann Pixora deine bisherigen Regeln sichern und ersetzen.",
                     "Keep your rules, or let Pixora back them up and replace them with the local Pixora rules.")[en])
        elif status == "blocked":
            reasons = {i.reason for i in items}
            if "source" in reasons:
                explain(("Öffne eine vollständige Kopie von Pixora.", "Open a complete copy of Pixora.")[en])
            elif "location" in reasons:
                explain(("Pixora schreibt nur in deine Benutzerordner. Prüfe den Zielpfad.",
                         "Pixora only writes to your user folders. Check the destination path.")[en])
            else:
                explain(("Deine Dateien bleiben erhalten. Möchtest du Pixora hier installieren, "
                         "benenne den vorhandenen Eintrag um und wähle „Erneut prüfen“.",
                         "Your files are safe. To install Pixora here, rename the existing item and choose “Check again”.")[en])
        if items:
            self.paths = QComboBox()
            for item in items:
                self.paths.addItem(str(item.path), item)
            if len(items) == 1:
                explain(str(items[0].path), "note")
            else:
                layout.addWidget(self.paths)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        caption = ("Behalten", "Keep mine") if status == "blocked" else ("Schließen", "Close")
        button(controls, caption[en], self.reject).setDefault(True)
        controls.addStretch()
        if items and not any(i.reason in ("source", "location") for i in items):
            button(controls, ("Ordner öffnen", "Open folder")[en],
                   lambda: open_folder(self, self.paths.currentData(), en))
        button(controls, ("Erneut prüfen", "Check again")[en], self.recheck)
        if takeover:
            button(controls, ("Sichern und ersetzen …", "Back up and replace …")[en], lambda: self.run("replace_rules"))
        self.resize(610, layout.totalHeightForWidth(610))

    def recheck(self):
        manager = self.parent()
        manager.select(manager.forms.currentIndex())
        self.accept()

    def run(self, mode):
        if review_component(self.parent(), (self.key,), mode):
            self.accept()


class Backups(QDialog):
    def __init__(self, manager):
        super().__init__(manager)
        self.resize(812, 430)
        self.en = en = manager.english
        self.setWindowTitle(("Sicherungen", "Backups")[en])
        layout = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setHeaderLabels(("Datum", "Größe", "Version", "Status") if not en else
                                  ("Date", "Size", "Version", "Status"))
        for index, width in enumerate((174, 108, 225)):
            self.tree.setColumnWidth(index, width)
        layout.addWidget(self.tree)
        self.note = QLabel()
        self.note.setTextFormat(Qt.PlainText)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.open = button(controls, ("Ordner öffnen", "Open folder")[en], self.open_folder)
        self.trash = button(controls, ("In den Papierkorb", "Move to trash")[en], self.discard, "remove")
        controls.addStretch()
        self.restore = button(controls, name("rollback", en), self.revert)
        self.tree.currentItemChanged.connect(self.changed)
        self.reload()

    def reload(self):
        self.tree.clear()
        en = self.en
        for snap in data.history():
            label = (("Wird benötigt", "In use") if snap.protected else ("Frei", "Unreferenced"))
            if not snap.valid:
                label = ("Geändert", "Modified")
            item = row(self.tree, snap.created.strftime("%Y-%m-%d  %H:%M"), size_text(snap.size, en),
                       snap.versions(), label[en])
            item.setData(0, Qt.UserRole, snap)
        self.tree.setCurrentItem(self.tree.topLevelItem(0))
        self.changed()

    def changed(self):
        current = self.tree.currentItem()
        self.snap = snap = current.data(0, Qt.UserRole) if current else None
        self.open.setEnabled(bool(snap))
        self.trash.setEnabled(bool(snap and snap.valid and not snap.protected))
        self.restore.setEnabled(bool(snap and snap.valid and any(r["managed"] for r in snap.records.values())))
        if snap:
            hint = ("Originale bleiben für die Deinstallation gesichert.",
                    "Original files are kept for uninstallation.")[self.en]
            self.note.setText(f"{snap.path}\n{len(snap.records)} · {hint}")
        else:
            self.note.setText(("Noch keine Sicherungen mit Versionsverlauf.",
                               "No versioned backups yet.")[self.en])

    def open_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.snap.path)))

    def revert(self):
        if review_component(self.parent(), (), "rollback", snapshot=self.snap.path):
            self.reload()

    def discard(self):
        snap = self.snap
        title = self.trash.text()
        if QMessageBox.question(self, title, str(snap.path), defaultButton=QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            if snap.protected or not snap.valid or data.snapshot(theme.packages(), snap.path) != snap:
                raise RuntimeError(data.STALE)
            if not QFile(str(snap.path)).moveToTrash():
                raise OSError(str(snap.path))
            self.reload()
        except ERRORS as exc:
            QMessageBox.warning(self, "Pixora", self.parent().translate(str(exc)))


def channel(manager):
    value = manager.settings.value("updates/channel", "stable")
    return value if value in updates.CHANNELS else "stable"


def channel_name(key, en):
    return ("Online · Stabil", "Online · Stable")[en] if key == "stable" else (
        "Online · Entwicklung", "Online · Development")[en]


def fetch(owner, url, limit, finished, bar=None):
    """Asynchronous, bounded HTTPS. No redirect, credentials or automatic installation."""
    network = QNetworkAccessManager(owner)
    request = QNetworkRequest(QUrl(url))
    request.setTransferTimeout(20000)
    request.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.ManualRedirectPolicy)
    reply = network.get(request)
    reply.setReadBufferSize(65536)
    body = bytearray()

    def read():
        body.extend(reply.readAll().data())
        if len(body) > limit:
            reply.abort()
        elif bar:
            bar.setValue(len(body))

    def done():
        error = ""
        if reply.error() != QNetworkReply.NoError or reply.attribute(QNetworkRequest.HttpStatusCodeAttribute) != 200:
            error = reply.errorString()
        else:
            read()
        # A modal review starts a nested event loop. Let Qt unwind finished
        # and dispose of the HTTP reply before entering that loop.
        reply.deleteLater()
        network.deleteLater()
        QTimer.singleShot(0, owner, lambda: finished(bytes(body), error))

    reply.readyRead.connect(read)
    reply.finished.connect(done)
    return reply


def automatic(manager):
    if manager.preview or not manager.settings.value("updates/automatic", False, type=bool):
        return
    selected = channel(manager)

    def complete(content, error):
        if error or selected != channel(manager) or manager.available:
            return
        try:
            manager.available = updates.release(selected, content)
            # A background check must not change the action under the pointer.
            manager.use_online = not manager.inventory.isVisible()
            update_caption(manager)
        except ValueError:
            pass

    fetch(manager, updates.BASE + updates.CHANNELS[selected][0], updates.MAX_METADATA, complete)


def update_caption(manager):
    en = manager.english
    info = manager.available
    caption = "  " + manager.translate("Pakete")
    if info and info.channel == channel(manager):
        try:
            if manager.groups:
                keys = manager.managed_components if manager.components is None else manager.components
                pending = any(release_status(manager.groups[key][0], manager.versions[key], info) == "newer"
                              for key in keys)
            else:
                packages = theme.packages()
                pending = any(info.since(build) for key in data.installed(packages)
                              for build in data.installed_builds(packages, key))
            if pending:
                caption += "  •"
        except ERRORS:
            pass
    else:
        info = None
        manager.use_online = False
    manager.package_nav.setText(caption)
    if manager.groups:
        source = manager.source
        with QSignalBlocker(source):
            source.clear()
            source.addItem(("Lokale Dateien", "Local files")[en] + " · " + manager.local_build["version"], "local")
            source.setItemData(0, display(manager.local_build) + "\n" + str(runtime.IMAGE or ROOT), Qt.ToolTipRole)
            if info:
                source.addItem(channel_name(info.channel, en) + " · " + info.build["version"], "online")
                source.setItemData(1, display(info.build) + "\n" + info.url, Qt.ToolTipRole)
            source.setCurrentIndex(int(manager.use_online))
            source.setVisible(bool(info))
            manager.local_source.setVisible(not info)
            manager.local_source.setText(source.itemText(0))
            manager.local_source.setToolTip(source.itemData(0, Qt.ToolTipRole))
        manager.inventory_text()


class Updates(QDialog):
    def __init__(self, manager, download=False):
        super().__init__(manager)
        self.resize(760, 480)
        self.en = en = manager.english
        self.setWindowTitle(("Pixora · Online-Updates", "Pixora · Online updates")[en])
        self.reply = None
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.target = QComboBox()
        chosen = data.installed(theme.packages())
        self.saved_index = 0 if chosen else -1
        if chosen:
            self.target.addItem(("Gespeicherte Auswahl", "Saved selection")[en], chosen)
        for key in COMPONENTS:
            self.target.addItem(TITLES[key][en], (key,))
        current = manager.inventory.currentItem()
        if current:
            self.target.setCurrentIndex(list(COMPONENTS).index(current.data(0, Qt.UserRole)) + bool(chosen))
        self.target.currentIndexChanged.connect(self.show_info)
        controls.addWidget(self.target, 1)
        self.channels = QComboBox()
        self.channels.addItem(("Stabil", "Stable")[en], "stable")
        self.channels.addItem(("Entwicklung", "Development")[en], "development")
        self.channels.setCurrentIndex(self.channels.findData(channel(manager)))
        self.channels.currentIndexChanged.connect(self.change_channel)
        controls.addWidget(self.channels)
        self.check = button(controls, ("Jetzt prüfen", "Check now")[en], self.check_online)
        self.check.setDefault(True)
        overview = QHBoxLayout()
        layout.addLayout(overview)
        self.summary = QLabel()
        self.summary.setObjectName("status")
        self.summary.setTextFormat(Qt.PlainText)
        overview.addWidget(self.summary, 1)
        self.history = button(overview, "", self.show_info)
        self.history.setCheckable(True)
        self.notes = QTextBrowser()
        self.notes.document().setDocumentMargin(12)
        layout.addWidget(self.notes)
        hint = QLabel(("Du bestätigst die Änderungen nach dem Download. Der Manager selbst bleibt unverändert.",
                       "You can review changes after downloading. The manager itself stays unchanged.")[en])
        hint.setWordWrap(True)
        hint.setObjectName("note")
        layout.addWidget(hint)
        self.bar = QProgressBar()
        self.bar.hide()
        layout.addWidget(self.bar)
        line = QHBoxLayout()
        layout.addLayout(line)
        auto = QCheckBox(("Beim Start nach Updates suchen", "Check for updates at startup")[en])
        auto.setChecked(manager.settings.value("updates/automatic", False, type=bool))
        auto.toggled.connect(lambda value: manager.settings.setValue("updates/automatic", value))
        line.addWidget(auto)
        line.addStretch()
        self.cancel = button(line, ("Schließen", "Close")[en], self.reject)
        self.download = button(line, ("Herunterladen und prüfen", "Download and review")[en], self.obtain, "apply")
        self.show_info()
        if download and self.download.isEnabled():
            self.obtain()

    def reject(self):
        # The reply may already be gone while its completion is queued.
        reply, self.reply = self.reply, None
        if reply is not None and isValid(reply):
            reply.abort()
        super().reject()

    def change_channel(self):
        manager = self.parent()
        manager.settings.setValue("updates/channel", self.channels.currentData())
        manager.available = None
        update_caption(manager)
        self.show_info()

    def start(self, url, size, handler):
        self.cancel.setText(("Abbrechen", "Cancel")[self.en])
        self.download.setEnabled(False)
        self.check.setEnabled(False)
        self.history.setEnabled(False)
        self.channels.setEnabled(False)
        self.target.setEnabled(False)
        self.bar.setRange(0, size)
        self.bar.setValue(0)
        self.bar.show()

        def complete(content, error):
            if self.reply is not reply:
                return
            self.reply = None
            self.cancel.setText(("Schließen", "Close")[self.en])
            self.check.setEnabled(True)
            self.history.setEnabled(True)
            self.channels.setEnabled(True)
            self.target.setEnabled(True)
            self.bar.hide()
            try:
                if error:
                    raise RuntimeError(error)
                self.show_info()
                handler(content)
            except ERRORS as exc:
                if not size:
                    self.parent().available = None
                    update_caption(self.parent())
                self.show_info()
                self.history.hide()
                self.summary.setText((("Download fehlgeschlagen", "Download failed") if size else
                                      ("Online-Prüfung fehlgeschlagen", "Update check failed"))[self.en])
                self.notes.setPlainText(str(exc) + "\n" + url)

        reply = fetch(self, url, size or updates.MAX_METADATA, complete, self.bar if size else None)
        self.reply = reply

    def check_online(self):
        selected = self.channels.currentData()

        def receive(content):
            self.parent().available = updates.release(selected, content)
            self.parent().use_online = True
            update_caption(self.parent())
            self.show_info()

        self.start(updates.BASE + updates.CHANNELS[selected][0], 0, receive)

    def show_info(self):
        manager = self.parent()
        en = self.en
        info = manager.available
        known = info and info.channel == self.channels.currentData()
        chosen = self.target.currentData()
        keys = component_selection(chosen)
        lines = []
        statuses = {}
        for key in keys:
            status, versions, *_ = manager.groups[key]
            local = status
            if known:
                status = component_status(manager, key, info)
            statuses[key] = status
            if status in PROTECTED:
                caption = ("Wird übersprungen", "Will skip") if len(chosen) > 1 else ("Geschützt", "Protected")
                lines.append(TITLES[key][en] + " · " + caption[en] + " · " + protection_hint(manager, key, status))
                continue
            if self.target.currentIndex() == self.saved_index and local in ("edited", "different"):
                lines.append(TITLES[key][en] + " · " + ("Eigene Änderungen bleiben erhalten.",
                                                       "Local changes will be kept.")[en])
                continue
            installed = ("Installiert", "Installed")[en] + " · " + (", ".join(versions) or "—")
            lines.append(TITLES[key][en] + " · " + installed + (" · " + STATUS[status][en] if known else ""))
        eligible = any(statuses[k] not in PROTECTED and statuses[k] != "current" for k in chosen)
        self.download.setEnabled(bool(known) and eligible)
        self.history.hide()
        self.summary.setToolTip(info.url if known else updates.BASE)
        if known:
            self.summary.setText(f"Online · {display(info.build)}   ·   {info.build['date']}   ·   {size_text(info.size, en)}")
            builds = [b for key in keys for b in manager.versions[key]]
            changes = [info.since(build) for build in builds]
            recent = max(changes, key=len, default=()) if None not in changes else ()
            if None in changes:
                lines.extend(["", ("Diese Ausgabe kann älter als die installierte Version sein.",
                                   "This release may be older than the installed version.")[en]])
            summary = info.changes
            heading = ("Neues in dieser Ausgabe", "Release notes")[en]
            if recent:
                self.history.show()
                self.history.setText(("Versionshinweise", "Release notes")[en] if self.history.isChecked()
                                     else ("Einzelne Änderungen", "Individual changes")[en])
                if self.history.isChecked():
                    summary = recent
                    heading = ("Seit der installierten Version", "Since the installed version")[en]
            if summary:
                lines.extend(["", heading, *("• " + item for item in summary)])
        else:
            self.summary.setText(("Online-Version noch nicht geprüft", "Online version not checked yet")[en])
            lines.extend(["", ("„Jetzt prüfen“ lädt nur Versionsdaten von GitHub Pages.",
                               "“Check now” only downloads version information from GitHub Pages.")[en]])
        self.notes.setPlainText("\n".join(lines))

    def obtain(self):
        manager = self.parent()
        info = manager.available
        groups = self.target.currentData()
        batch = self.target.currentIndex() == self.saved_index
        manager.use_online = True
        update_caption(manager)

        def receive(content):
            with tempfile.TemporaryDirectory(prefix="pixora-update-") as directory:
                with progress(manager):
                    source = updates.unpack(info, content, Path(directory) / "source")
                if review_component(manager, groups, "update", source, dict(info.build, channel=info.channel), batch=batch):
                    self.accept()

        self.start(info.url, info.size, receive)
