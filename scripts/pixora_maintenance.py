"""On-demand package details, remote updates and verified backup history."""
from pathlib import Path
import subprocess
import tarfile
import tempfile

from PySide6.QtCore import QFile, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                               QProgressBar, QPushButton, QTextBrowser, QTreeWidget, QVBoxLayout)

import pixora_actions as actions
import pixora_maintenance_data as data
import pixora_runtime as runtime
import pixora_theme as theme
import pixora_updates as updates
from pixora_packages import COMPONENTS, ICON_FILES, ROOT
from pixora_progress import progress
from pixora_review import Review, name, row
from pixora_setup import requirements, size_text
from pixora_version import display

TITLES = {
    "icons": ("Symbole", "Icons"), "plasma": ("Plasma und Farben", "Plasma and colors"),
    "frames": ("Fensterrahmen", "Window frames"), "cursors": ("Mauszeiger", "Cursors"),
    "wallpapers": ("Hintergründe", "Wallpapers"), "widgets": ("Widgets", "Widgets"),
    "kvantum": ("Kvantum", "Kvantum"), "konsole": ("Konsole", "Konsole"), "kitty": ("Kitty", "Kitty"),
    "nvim": ("Neovim", "Neovim"), "lazyvim": ("LazyVim", "LazyVim"),
    "p10k": ("Powerlevel10k", "Powerlevel10k"), "mime": ("Dateitypen", "File types"),
}
ERRORS = (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyError, tarfile.TarError, EOFError)


def inventory(manager, packages):
    """Fingerprint each installed asset only once, including shared wallpapers."""
    names = dict.fromkeys(n for group in COMPONENTS.values() for n in group)
    by_name = {n: packages.inspect(n, copy_icon=n in ICON_FILES) for n in names}
    manager.package_items = ([i for i in by_name.values() if any(i.name in COMPONENTS[c] for c in manager.components)]
                             if manager.components is not None else packages.install_plan())
    manager.versions = {}
    manager.groups = {}
    for key, names in COMPONENTS.items():
        group = [by_name[n] for n in names]
        online = [item for item in group if packages.online_copy(item)]
        needed = requirements((key,)) + packages.problems(group)
        present = [i for i in group if i.old]
        builds = list(data.installed_builds(packages, key))
        edited = any(packages.managed(i.name, i.path) and packages.entries[i.name]["digest"] != i.old
                     for i in present)
        versions = sorted(set(map(display, builds)))
        manager.versions[key] = builds
        status = ("Aktuell", "Up to date")
        if any(i.action == "blocked" for i in group):
            status = ("Konflikt", "Conflict")
        elif edited:
            status = ("Bearbeitet", "Edited")
        elif needed:
            status = ("Voraussetzung fehlt", "Missing requirement")
        elif not present:
            status = ("Nicht installiert", "Not installed")
        elif len(present) != len(group):
            status = ("Unvollständig", "Incomplete")
        elif online:
            status = ("Online-Version", "Online version")
        elif any(i.action == "replace" for i in present):
            status = ("Update verfügbar", "Update available") if builds else ("Abweichend", "Different")
        elif not builds:
            status = ("Unverwaltet", "Unmanaged")
        manager.groups[key] = (status, versions, group, needed)
    manager.local_build = packages.build
    manager.managed_components = data.managed_groups(packages)


def restore_keys(component, saved):
    """Only offer to undo settings recorded for this particular component."""
    if component == "wallpapers":
        return sorted(k for k in saved if k.startswith("screen-"))
    keys = {"kvantum": ("kvantum", "widget"), "plasma": (*actions.ACTIVATION["plasma"], "accent_color"),
            "kitty": ("kitty", "variant"), "p10k": ("p10k",)}.get(component, actions.ACTIVATION.get(component, ()))
    return [k for k in keys if k in saved]


def release_status(status, builds, info):
    """Use the same comparison in the package table and the online review."""
    if not info or status[1] not in ("Up to date", "Update available", "Online version"):
        return status
    changes = [info.since(build) for build in builds]
    if any(changes):
        return ("Update verfügbar", "Update available")
    if None in changes:
        return ("Stand vergleichen", "Compare versions")
    return ("Aktuell", "Up to date")


def fill(manager):
    tree, en = manager.inventory, manager.english
    info = manager.available
    if info and info.channel != channel(manager):
        info = None
    selected = tree.currentItem().data(0, Qt.UserRole) if tree.currentItem() else None
    tree.clear()
    tree.setHeaderLabels(("Komponente", "Status", "Installiert", "Quelle vor Ort") if not en else
                         ("Component", "Status", "Installed", "Local source"))
    if info:
        tree.headerItem().setText(3, ("Stabil", "Stable")[en] if info.channel == "stable" else
                                  ("Entwicklung", "Development")[en])
    for index, width in enumerate((158, 163, 162)):
        tree.setColumnWidth(index, width)
    for key, (status, versions, group, needed) in manager.groups.items():
        label = ", ".join(versions) if len(versions) < 2 else ("Gemischt", "Mixed")[en]
        status = release_status(status, manager.versions[key], info)
        entry = row(tree, TITLES[key][en], status[en], label or "—",
                    display(info.build if info else manager.local_build))
        entry.setData(0, Qt.UserRole, key)
        entry.setToolTip(0, "\n".join(str(i.path) for i in group))
        entry.setToolTip(1, "\n".join(manager.translate(i) for i in needed) or status[en])
        entry.setToolTip(2, "\n".join(versions) or "—")
        entry.setToolTip(3, info.url if info else str(runtime.IMAGE or ROOT))
        if selected == key or (not selected and key == next(iter(manager.managed_components), "icons")):
            tree.setCurrentItem(entry)


def review_component(manager, keys, mode, source=ROOT, build=None, snapshot=None):
    if manager.preview:
        return False
    try:
        plan = data.rollback(snapshot) if snapshot else data.scope(keys, mode, source, build)
        dialog = Review(manager, plan)
        if build:
            version = display(build)
            hint = (f"Online-Pakete · {version} · Diese Version kann älter als die installierte sein.",
                    f"Online packages · {version} · This version may be older than the installed one.")
            dialog.note.setText(hint[manager.english] + "\n" + dialog.note.text())
        if not dialog.exec():
            return False
        with progress(manager) as report:
            backup = data.apply(plan, report)
        manager.select(manager.forms.currentIndex())
        if backup:
            manager.show_status("Sicherung · {}", str(backup))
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
        status, versions, group, needed = manager.groups[key]
        summary = QLabel(status[en] + "  ·  " + (", ".join(versions) or "—") + "\n" + str(runtime.IMAGE or ROOT))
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
        for mode in ("update", "repair", "reinstall", "uninstall"):
            button(controls, name(mode, en), lambda _, m=mode: self.run(m),
                   "remove" if mode == "uninstall" else "")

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
        network.deleteLater()
        finished(bytes(body), error)

    reply.readyRead.connect(read)
    reply.finished.connect(done)
    return reply


def automatic(manager):
    if manager.preview or not manager.settings.value("updates/automatic", False, type=bool):
        return
    selected = channel(manager)

    def complete(content, error):
        if error or selected != channel(manager):
            return
        try:
            manager.available = updates.release(selected, content)
            update_caption(manager)
        except ValueError:
            pass

    fetch(manager, updates.BASE + updates.CHANNELS[selected][0], updates.MAX_METADATA, complete)


def update_caption(manager):
    en = manager.english
    info = manager.available
    caption = "  " + manager.translate("Pakete")
    if info and info.channel == channel(manager):
        manager.online.setText("Online · " + display(info.build))
        manager.online.setToolTip("\n".join(info.changes))
        try:
            packages = theme.packages()
            keys = data.installed(packages)
            if any(info.since(build) for key in keys for build in data.installed_builds(packages, key)):
                caption += "  •"
        except ERRORS:
            pass
    else:
        manager.online.setText(("Online-Updates …", "Online updates …")[en])
        manager.online.setToolTip("")
    manager.package_nav.setText(caption)
    if manager.groups:
        fill(manager)


class Updates(QDialog):
    def __init__(self, manager):
        super().__init__(manager)
        self.resize(760, 480)
        self.en = en = manager.english
        self.setWindowTitle("Pixora · Updates")
        self.reply = None
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.channels = QComboBox()
        self.channels.addItem(("Stabil", "Stable")[en], "stable")
        self.channels.addItem(("Entwicklung", "Development")[en], "development")
        self.channels.setCurrentIndex(self.channels.findData(channel(manager)))
        self.channels.currentIndexChanged.connect(self.change_channel)
        controls.addWidget(self.channels)
        auto = QCheckBox(("Beim Start nach Updates suchen", "Check for updates at startup")[en])
        auto.setChecked(manager.settings.value("updates/automatic", False, type=bool))
        auto.toggled.connect(lambda value: manager.settings.setValue("updates/automatic", value))
        controls.addWidget(auto)
        controls.addStretch()
        self.check = button(controls, ("Jetzt prüfen", "Check now")[en], self.check_online)
        self.notes = QTextBrowser()
        layout.addWidget(self.notes)
        self.bar = QProgressBar()
        self.bar.hide()
        layout.addWidget(self.bar)
        line = QHBoxLayout()
        layout.addLayout(line)
        self.target = QComboBox()
        chosen = data.installed(theme.packages())
        if chosen:
            self.target.addItem(("Installierte Auswahl", "Installed selection")[en], chosen)
        for key in COMPONENTS:
            self.target.addItem(TITLES[key][en], (key,))
        current = manager.inventory.currentItem()
        if current:
            self.target.setCurrentIndex(list(COMPONENTS).index(current.data(0, Qt.UserRole)) + bool(chosen))
        self.target.currentIndexChanged.connect(self.show_info)
        line.addWidget(self.target)
        line.addStretch()
        self.download = button(line, ("Herunterladen und prüfen", "Download and review")[en], self.obtain, "apply")
        self.show_info()

    def reject(self):
        if self.reply:
            self.reply.abort()
        super().reject()

    def change_channel(self):
        manager = self.parent()
        manager.settings.setValue("updates/channel", self.channels.currentData())
        manager.available = None
        update_caption(manager)
        self.show_info()

    def start(self, url, size, handler):
        self.download.setEnabled(False)
        self.check.setEnabled(False)
        self.channels.setEnabled(False)
        self.target.setEnabled(False)
        self.bar.setRange(0, size)
        self.bar.setValue(0)
        self.bar.show()

        def complete(content, error):
            self.reply = None
            self.check.setEnabled(True)
            self.channels.setEnabled(True)
            self.target.setEnabled(True)
            self.bar.hide()
            self.show_info()
            try:
                if error:
                    raise RuntimeError(error)
                handler(content)
            except ERRORS as exc:
                self.notes.setPlainText(("Download fehlgeschlagen", "Download failed")[self.en]
                                        + " · " + str(exc) + "\n" + url)

        self.reply = fetch(self, url, size or updates.MAX_METADATA, complete, self.bar if size else None)

    def check_online(self):
        selected = self.channels.currentData()

        def receive(content):
            self.parent().available = updates.release(selected, content)
            update_caption(self.parent())
            self.show_info()

        self.start(updates.BASE + updates.CHANNELS[selected][0], 0, receive)

    def show_info(self):
        manager = self.parent()
        en = self.en
        info = manager.available
        known = info and info.channel == self.channels.currentData() and self.target.currentData()
        self.download.setEnabled(bool(known))
        lines = []
        for key in self.target.currentData() or ():
            status, versions, *_ = manager.groups[key]
            if known:
                status = release_status(status, manager.versions[key], info)
            lines.append(TITLES[key][en] + " · " + status[en] + " · " + (", ".join(versions) or "—"))
        if known:
            version = display(info.build)
            lines.extend(["", ("Online verfügbar", "Available online")[en] + f" · {version} · {info.build['date']}",
                          size_text(info.size, en) + " · " + info.url, ""])
            builds = [b for key in self.target.currentData() for b in manager.versions[key] if b]
            changes = [info.since(build) for build in builds]
            if changes and all(change is not None for change in changes):
                summary = max(changes, key=len)
                lines.append((("Seit der installierten Version", "Since the installed version") if summary else
                              ("Bereits auf diesem Stand.", "Already at this version."))[en])
            else:
                summary = info.changes
                lines.append(("Änderungen in dieser Ausgabe", "Changes in this build")[en])
            if builds and None in changes:
                lines.append(("Diese Quelle kann älter als die lokale Version sein.",
                              "This source may be older than your local version.")[en])
            lines.extend("• " + item for item in summary)
        else:
            lines.extend(["", ("Die Prüfung lädt nur Versionsdaten von GitHub Pages.",
                               "Checking only downloads version information from GitHub Pages.")[en]])
        lines.extend(["", ("Nur die ausgewählten Pakete werden nach deiner Bestätigung installiert. "
                           "Der Manager selbst bleibt unverändert.",
                           "Only selected packages will be installed after review. The manager itself stays unchanged.")[en]])
        self.notes.setPlainText("\n".join(lines))

    def obtain(self):
        manager = self.parent()
        info = manager.available
        groups = self.target.currentData()

        def receive(content):
            with tempfile.TemporaryDirectory(prefix="pixora-update-") as directory:
                with progress(manager):
                    source = updates.unpack(info, content, Path(directory) / "source")
                if review_component(manager, groups, "update", source, dict(info.build, channel=info.channel)):
                    self.accept()

        self.start(info.url, info.size, receive)
