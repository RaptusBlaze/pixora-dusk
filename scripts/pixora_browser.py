"""Local icon catalogue and per-launcher icon choices for Pixora Theme Manager."""
from collections import Counter
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDialog, QFileDialog,
                               QFrame, QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QSizePolicy,
                               QStackedWidget, QTabBar, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import pixora_browser_data as data


CATEGORIES = {
    "apps": ("Anwendungen", "Applications"), "actions": ("Aktionen", "Actions"),
    "mimetypes": ("Dateitypen", "File types"), "places": ("Orte", "Places"),
    "devices": ("Geräte", "Devices"), "categories": ("Kategorien", "Categories"),
    "distributor-logo": ("Distributionen", "Distributions"), "status": ("Status", "Status"),
}
STATUS = {"covered": ("Enthalten", "Covered"), "missing": ("Fehlt", "Missing"),
          "absolute": ("Fester Pfad", "Fixed path"), "assigned": ("Zugewiesen", "Assigned"),
          "changed": ("Extern geändert", "Edited elsewhere")}


def picture(icon, size):
    """Preserve the aspect ratio inside a transparent square, including on PNG export."""
    result = QPixmap(size, size)
    result.fill(Qt.transparent)
    with QPainter(result) as painter:
        QIcon(str(icon.path)).paint(painter, result.rect(), Qt.AlignCenter)
    return result


def export_icon(icon, path, size):
    protected = [data.theme.ROOT / name for name in ("pixora", "pixora-dark", "pixora-accent")]
    protected.append(data.theme.DATA / "pixora/launcher-icons")
    dest = path.resolve()
    if (path.is_symlink() or path.suffix.lower() not in (".svg", ".png")
            or any(dest.is_relative_to(folder.resolve()) for folder in protected)):
        raise ValueError(str(path))
    out = QSaveFile(str(path))
    if not out.open(QIODevice.WriteOnly):
        raise OSError(out.errorString())
    if path.suffix.lower() == ".svg":
        raw = icon.path.read_bytes()
        ok = out.write(raw) == len(raw)
    else:
        ok = picture(icon, size).save(out, "PNG")
    if not ok or not out.commit():
        raise OSError(out.errorString())


def label(text="", name="note"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(text)
    widget.setAutoDefault(False)
    if primary:
        widget.setObjectName("apply")
    widget.clicked.connect(callback)
    return widget


class Browser(QDialog):
    def __init__(self, parent, desktop_id=None):
        super().__init__(parent)
        self.en = parent.english
        self.preview = parent.preview
        self.target = self.pinned = self.selected = None
        self.icons = {item.id: item for item in data.catalog()}
        self.pictures = {key: QIcon(str(item.path)) for key, item in self.icons.items()}
        self.setWindowTitle(self.t("Symbolbrowser", "Icon browser"))
        self.resize(1040, 670)
        self.setStyleSheet("""
            QFrame#detail, QFrame#detail QLabel {background:#2d2936}
            QFrame#detail {border:1px solid #494058;border-radius:6px}
            QLineEdit {background:#191621;border:1px solid #625565;border-radius:4px;padding:8px}
            QLineEdit:focus {border-color:#fbb954}
            QListWidget {background:#191621;border:1px solid #494058;border-radius:5px;padding:5px}
            QListWidget::item {border-radius:4px;padding:4px}
            QListWidget::item:hover {background:#393346}
            QListWidget::item:selected {background:#365982;color:#fff1cd}
            QTabBar::tab {padding:9px 18px;font-weight:bold;color:#c4b9ce;border-bottom:3px solid #494058}
            QTabBar::tab:selected {border-color:#fbb954;color:#ffda92}
            QLabel#heading {font-weight:bold;font-size:17px}
            QFrame#detail QLabel#light {background:#fff1cd;border-radius:4px}
            QFrame#detail QLabel#dark {background:#191621;border-radius:4px}
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 14, 20, 14)
        outer.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(label(self.windowTitle(), "title"), 1)
        self.tabs = QTabBar()
        self.tabs.addTab(self.t("Symbole", "Icons"))
        self.tabs.addTab(self.t("Anwendungen", "Applications"))
        top.addWidget(self.tabs)
        outer.addLayout(top)
        self.pages = QStackedWidget()
        outer.addWidget(self.pages, 1)
        self.tabs.currentChanged.connect(self.switch_page)
        self.create_gallery()
        self.create_inventory()
        bottom = QHBoxLayout()
        self.info = label("", "status")
        bottom.addWidget(self.info, 1)
        bottom.addWidget(button(self.t("Schließen", "Close"), self.reject))
        outer.addLayout(bottom)
        self.reload(desktop_id)
        if desktop_id:
            self.tabs.setCurrentIndex(1)

    def t(self, de, en):
        return en if self.en else de

    def page(self, placeholder, search, filters):
        page = QWidget()
        self.pages.addWidget(page)
        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        main = QVBoxLayout()
        layout.addLayout(main, 1)
        tools = QHBoxLayout()
        search.setPlaceholderText(placeholder)
        search.setAccessibleName(placeholder)
        search.setClearButtonEnabled(True)
        tools.addWidget(search, 1)
        tools.addWidget(filters)
        main.addLayout(tools)
        panel = QFrame()
        panel.setObjectName("detail")
        panel.setFixedWidth(326)
        right = QVBoxLayout(panel)
        right.setContentsMargins(16, 16, 16, 16)
        right.setSpacing(10)
        layout.addWidget(panel)
        return main, right

    def create_gallery(self):
        self.search, self.categories = QLineEdit(), QComboBox()
        main, detail = self.page(self.t("Name, Alias oder Dateityp suchen …", "Search names, aliases or file types …"),
                                 self.search, self.categories)
        self.categories.addItem(self.t("Alle Kategorien", "All categories"), "")
        for key, title in CATEGORIES.items():
            self.categories.addItem(title[self.en], key)
        self.grid = QListWidget()
        self.grid.setViewMode(QListView.IconMode)
        self.grid.setResizeMode(QListView.Adjust)
        self.grid.setMovement(QListView.Static)
        self.grid.setGridSize(QSize(103, 86))
        self.grid.setIconSize(QSize(48, 48))
        self.grid.setUniformItemSizes(True)
        self.grid.setTextElideMode(Qt.ElideMiddle)
        self.grid.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.grid.currentItemChanged.connect(self.select_icon)
        main.addWidget(self.grid, 1)
        self.matches = label()
        main.addWidget(self.matches)
        self.search.textChanged.connect(self.filter_gallery)
        self.categories.currentIndexChanged.connect(self.filter_gallery)

        self.title, self.category = label("", "heading"), label()
        detail.addWidget(self.title)
        detail.addWidget(self.category)
        self.samples = []
        preview = QHBoxLayout()
        for background in ("light", "dark"):
            sample = label("", background)
            sample.setAlignment(Qt.AlignCenter)
            sample.setFixedHeight(138)
            preview.addWidget(sample, 1)
            self.samples.append(sample)
        detail.addLayout(preview)
        size = QHBoxLayout()
        size.addWidget(label(self.t("Vorschau und PNG", "Preview and PNG")), 1)
        self.sizes = QComboBox()
        for n in (16, 24, 32, 48, 64, 96, 128):
            self.sizes.addItem(f"{n} px", n)
        self.sizes.setCurrentIndex(4)
        self.sizes.currentIndexChanged.connect(self.render_icon)
        size.addWidget(self.sizes)
        detail.addLayout(size)
        names = QHBoxLayout()
        self.names = QComboBox()
        self.names.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.names.setAccessibleName(self.t("Name oder Alias", "Name or alias"))
        names.addWidget(self.names, 1)
        self.copy = button(self.t("Kopieren", "Copy"), self.copy_name)
        names.addWidget(self.copy)
        detail.addLayout(names)
        exports = QHBoxLayout()
        self.exports = []
        for extension in ("svg", "png"):
            export = button(self.t(extension.upper() + " speichern …", "Save " + extension.upper() + " …"),
                            lambda _, suffix=extension: self.export(suffix))
            self.exports.append(export)
            exports.addWidget(export)
        detail.addLayout(exports)
        detail.addStretch()
        self.target_label = label()
        self.pick = button(self.t("Anwendung wählen …", "Choose application …"), self.pick_app)
        self.assign = button(self.t("Symbol zuweisen …", "Assign icon …"), self.assign_target, True)
        detail.addWidget(self.target_label)
        detail.addWidget(self.assign)
        detail.addWidget(self.pick)

    def create_inventory(self):
        self.query, self.status = QLineEdit(), QComboBox()
        main, detail = self.page(self.t("Anwendung, Starter oder Symbol suchen …",
                                        "Search applications, launchers or icons …"), self.query, self.status)
        self.table = QTreeWidget()
        self.table.setRootIsDecorated(False)
        self.table.setHeaderLabels([self.t("Anwendung", "Application"), self.t("Symbol", "Icon"), "Status"])
        self.table.setColumnWidth(0, 224)
        self.table.setColumnWidth(1, 202)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.currentItemChanged.connect(self.select_app)
        self.table.itemDoubleClicked.connect(self.pick_icon)
        main.addWidget(self.table, 1)
        self.coverage = label()
        main.addWidget(self.coverage)
        self.query.textChanged.connect(self.filter_apps)
        self.status.currentIndexChanged.connect(self.filter_apps)

        self.app_title = label("", "heading")
        self.app_id = label()
        self.app_sample = label("", "dark")
        self.app_sample.setAlignment(Qt.AlignCenter)
        self.app_sample.setFixedHeight(116)
        self.app_icon = label("", "status")
        self.explanation = label()
        self.use_pinned = button("", self.assign_pinned, True)
        self.choose = button(self.t("Anderes Symbol wählen …", "Choose another icon …"), self.pick_icon)
        self.restore = button(self.t("Zuordnung aufheben …", "Restore original …"), self.reset)
        self.request = button(self.t("Symbol anfragen ↗", "Request icon ↗"), self.open_report)
        for widget in (self.app_title, self.app_id, self.app_sample, self.app_icon, self.explanation):
            detail.addWidget(widget)
        detail.addStretch()
        for widget in (self.use_pinned, self.choose, self.restore, self.request):
            detail.addWidget(widget)

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        if not index:
            self.pinned = None
            self.update_target()
        else:
            self.select_app()

    def reload(self, desktop_id=None):
        applications = data.applications(self.icons.values())
        self.apps = {a.id: a for a in applications}
        counts = Counter(a.status for a in applications)
        self.status.blockSignals(True)
        self.status.clear()
        self.status.addItem(self.t("Alle Anwendungen", "All applications") + f" ({len(self.apps)})", "")
        for key, status in STATUS.items():
            self.status.addItem(f"{status[self.en]} ({counts[key]})", key)
        self.status.blockSignals(False)
        self.query.clear()
        self.filter_apps(ident=desktop_id)
        self.filter_gallery()

    def filter_gallery(self):
        key = self.selected.id if self.selected else None
        category = self.categories.currentData()
        query = self.search.text().strip().casefold().replace("/", "-")
        words = query.split()
        apps = {}
        for app in self.apps.values():
            if app.artwork:
                apps.setdefault(app.artwork, []).extend((app.name, app.id))
        self.grid.blockSignals(True)
        self.grid.clear()
        active = 0
        matches = []
        for icon in self.icons.values():
            if category and icon.category != category:
                continue
            terms = " ".join((icon.name, *icon.aliases, *apps.get(icon.id, ()))).casefold()
            if not all(word in terms for word in words):
                continue
            exact = query and any(query == name.casefold() for name in (icon.name, *icon.aliases))
            matches.append((icon, exact))
        if query:
            matches.sort(key=lambda pair: not pair[1])
        for icon, exact in matches:
            if key == icon.id and (not matches[0][1] or exact):
                active = self.grid.count()
            item = QListWidgetItem(self.pictures[icon.id], icon.name, self.grid)
            item.setSizeHint(QSize(101, 84))
            item.setData(Qt.UserRole, icon.id)
            item.setToolTip("\n".join((icon.name, *icon.aliases)))
        self.grid.setCurrentRow(active)
        self.grid.blockSignals(False)
        self.select_icon()
        count = self.grid.count()
        self.matches.setText(self.t(f"{count} von {len(self.icons)} Symbolen", f"{count} of {len(self.icons)} icons"))

    def select_icon(self):
        item = self.grid.currentItem()
        self.selected = icon = self.icons[item.data(Qt.UserRole)] if item else None
        self.names.clear()
        if icon:
            names = [icon.name, *icon.aliases]
            self.names.addItems(names)
            query = self.search.text().strip().casefold().replace("/", "-")
            self.names.setCurrentIndex(next((i for i, n in enumerate(names) if query == n.casefold()), 0))
            category = CATEGORIES.get(icon.category, (icon.category,) * 2)[self.en]
            aliases = self.t("Alias", "alias") if len(icon.aliases) == 1 else self.t("Aliasse", "aliases")
            self.category.setText(f"{category} · {len(icon.aliases)} {aliases}" if icon.aliases else category)
        else:
            self.category.clear()
        self.title.setText(icon.name if icon else self.t("Keine Treffer", "No matches"))
        self.copy.setEnabled(bool(icon))
        for export in self.exports:
            export.setEnabled(bool(icon) and not self.preview)
        self.render_icon()
        self.update_target()

    def render_icon(self):
        for sample in self.samples:
            if self.selected:
                sample.setPixmap(picture(self.selected, self.sizes.currentData()))
            else:
                sample.clear()

    def update_target(self):
        app = self.apps.get(self.target)
        self.target_label.setText(self.t("Ziel · ", "Target · ") + app.name if app else
                                  self.t("Dieses Symbol für einen KDE-Starter verwenden.",
                                         "Use this icon for a KDE launcher."))
        self.pick.setEnabled(bool(self.selected))
        self.assign.setVisible(bool(app))
        self.assign.setEnabled(not self.preview and bool(self.selected and app and app.can_assign))

    def filter_apps(self, *_, ident=None):
        query, status = self.query.text().casefold().split(), self.status.currentData()
        self.table.blockSignals(True)
        self.table.clear()
        selected = None
        for app in self.apps.values():
            if status and status != app.status:
                continue
            terms = " ".join((app.name, app.id, app.icon, app.artwork or "", app.startup_wm_class)).casefold()
            if not all(word in terms for word in query):
                continue
            icon = app.artwork if app.status == "assigned" else app.icon
            item = QTreeWidgetItem(self.table, [app.name, icon or "—", STATUS[app.status][self.en]])
            item.setData(0, Qt.UserRole, app.id)
            if app.artwork in self.pictures:
                item.setIcon(0, self.pictures[app.artwork])
            item.setToolTip(0, str(app.path))
            item.setToolTip(1, app.icon)
            if app.id == ident:
                selected = item
        self.table.setCurrentItem(selected or self.table.topLevelItem(0))
        self.table.blockSignals(False)
        self.select_app()
        count = sum(app.status in ("covered", "assigned") for app in self.apps.values())
        self.coverage.setText(self.t(f"{count} von {len(self.apps)} Startern mit Pixora-Symbol.",
                                     f"{count} of {len(self.apps)} launchers have a Pixora icon."))

    def current_app(self):
        item = self.table.currentItem()
        return self.apps[item.data(0, Qt.UserRole)] if item else None

    def select_app(self):
        app = self.current_app()
        self.app_title.setText(app.name if app else self.t("Keine Treffer", "No matches"))
        self.app_id.setText(app.id if app else "")
        self.app_id.setToolTip(str(app.path) if app else "")
        self.app_icon.setText((app.icon or "—") if app and app.status != "assigned" else
                              app.artwork if app else "")
        icon = self.icons.get(app.artwork) if app else None
        if icon:
            self.app_sample.setPixmap(picture(icon, 80))
        else:
            self.app_sample.setText("—")
        notes = {
            "covered": self.t("Der Symbolname ist in Pixora enthalten.",
                              "The icon name is included in Pixora."),
            "absolute": self.t("Dieser Starter verwendet eine feste Datei und umgeht das Symbolthema.",
                               "This launcher uses a fixed file and bypasses the icon theme."),
            "missing": self.t("Kein Pixora-Treffer. Du kannst einen Ersatz wählen oder ein Symbol anfragen.",
                              "No match in Pixora. Choose a replacement or request an icon."),
            "assigned": self.t("Du hast diesem Starter eine eigene Kopie zugewiesen.",
                               "You assigned this launcher its own copy."),
            "changed": self.t("Die Zuordnung wurde extern geändert und bleibt geschützt.",
                              "The assignment changed externally and is protected."),
        }
        if app and not app.available:
            self.explanation.setText(self.t(
                "Das Programm wurde nicht gefunden. Du kannst die Zuordnung trotzdem aufheben.",
                "The executable is missing. You can still restore the original launcher."))
        else:
            self.explanation.setText(notes[app.status] if app else "")
        self.use_pinned.setVisible(bool(self.pinned))
        if self.pinned:
            name = self.use_pinned.fontMetrics().elidedText(self.pinned.name, Qt.ElideMiddle, 135)
            self.use_pinned.setText(self.t(f"{name} zuweisen …", f"Assign {name} …"))
            self.use_pinned.setIcon(self.pictures[self.pinned.id])
            self.use_pinned.setIconSize(QSize(24, 24))
            self.use_pinned.setToolTip(self.pinned.id)
        self.choose.setEnabled(bool(app and app.can_assign))
        self.use_pinned.setEnabled(self.choose.isEnabled() and not self.preview)
        self.restore.setEnabled(bool(app and app.status == "assigned") and not self.preview)
        self.request.setEnabled(bool(app and app.available) and not self.preview)

    def pick_app(self):
        self.pinned = self.selected
        self.status.setCurrentIndex(0)
        self.query.clear()
        self.tabs.setCurrentIndex(1)
        self.query.setFocus()

    def pick_icon(self):
        app = self.current_app()
        if not app or not app.can_assign:
            return
        self.target = app.id
        if not self.pinned:
            self.categories.setCurrentIndex(0)
            self.search.clear()
            self.selected = self.icons.get(app.artwork)
            self.filter_gallery()
            if self.grid.currentItem():
                self.grid.scrollToItem(self.grid.currentItem())
        self.tabs.setCurrentIndex(0)
        self.search.selectAll()
        self.search.setFocus()

    def copy_name(self):
        QApplication.clipboard().setText(self.names.currentText())
        self.info.setText(self.t("Kopiert · ", "Copied · ") + self.names.currentText())

    def export(self, suffix):
        if self.preview or not self.selected:
            return
        name = self.names.currentText() + "." + suffix
        dest, _ = QFileDialog.getSaveFileName(self, self.t("Symbol speichern", "Save icon"),
                                              name, f"{suffix.upper()} (*.{suffix})")
        if not dest:
            return
        path = Path(dest)
        if not path.suffix:
            path = path.with_suffix("." + suffix)
            if path.exists() and not self.confirm(self.t("Datei ersetzen?", "Replace file?"), str(path)):
                return
        try:
            if path.suffix.lower() != "." + suffix:
                raise ValueError(str(path))
            export_icon(self.selected, path, self.sizes.currentData())
            self.info.setText(self.t("Gespeichert · ", "Saved · ") + str(path))
        except (ValueError, OSError) as exc:
            self.error(exc)

    def confirm(self, title, text):
        prompt = QMessageBox(self)
        prompt.setWindowTitle(title)
        prompt.setTextFormat(Qt.PlainText)
        prompt.setText(text)
        prompt.setStandardButtons(QMessageBox.Cancel | QMessageBox.Ok)
        prompt.setDefaultButton(QMessageBox.Cancel)
        return prompt.exec() == QMessageBox.Ok

    def error(self, exc):
        self.info.setText(self.t("Nicht möglich · ", "Cannot proceed · ") + str(exc))

    def open_report(self):
        app = self.current_app()
        if not app or self.preview:
            return
        draft, url = data.report(app)
        if self.confirm(self.t("Symbol anfragen", "Request icon"),
                        self.t("Diese Angaben im Browser an GitHub übermitteln? Du sendest die Anfrage dort selbst.",
                               "Send these details to GitHub in your browser? You submit the request there.") +
                        "\n\n" + draft):
            if not QDesktopServices.openUrl(QUrl(url)):
                self.error(self.t("Browser nicht verfügbar", "Browser unavailable"))

    def assign_pinned(self):
        if self.pinned:
            self.change(self.current_app(), self.pinned)

    def assign_target(self):
        if self.selected:
            self.change(self.apps.get(self.target), self.selected)

    def reset(self):
        self.change(self.current_app(), None)

    def change(self, app, icon):
        if self.preview or app is None:
            return
        try:
            plan = data.plan_assignments({app.id: icon.id if icon else None})
            if not plan:
                self.info.setText(self.t("Bereits aktuell.", "Already up to date."))
                return
            change, = plan
            title = self.t("Symbol zuweisen", "Assign icon") if icon else self.t("Zuordnung aufheben", "Restore original")
            text = self.t("Nur dieser Starter wird für dein Konto angepasst. Die lokale Kopie hat Vorrang "
                          "vor Systemupdates, bis du die Zuordnung aufhebst.",
                          "Only this launcher changes for your account. The local copy takes precedence "
                          "over system updates until you restore the original.") if icon else self.t(
                "Die lokale Zuordnung wird aufgehoben. Dein bisheriger Starter wird wieder verwendet.",
                "Remove this assignment and use your previous launcher again.")
            before = app.artwork if app.status == "assigned" else change.before
            after = icon.id if icon else change.after
            if not self.confirm(title, f"{app.name}\n{before or '—'} → {after or '—'}\n\n{text}\n\n{change.path}"):
                return
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                data.apply_assignments(plan)
                refreshed = data.refresh_cache()
                self.target, self.pinned = app.id, None
                self.reload(app.id)
                self.tabs.setCurrentIndex(1)
                self.info.setText(self.t("Starter gespeichert.", "Launcher saved.") if refreshed else
                                  self.t("Gespeichert. KDE-Cache konnte nicht aktualisiert werden.",
                                         "Saved. The KDE cache could not be refreshed."))
            finally:
                QApplication.restoreOverrideCursor()
        except (RuntimeError, ValueError, OSError) as exc:
            self.error(exc)
