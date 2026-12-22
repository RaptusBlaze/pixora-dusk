#!/usr/bin/env python3
"""Pixora desktop appearance manager for Plasma 6."""
from pathlib import Path
import shutil
import subprocess
import sys

if __name__ == "__main__" and not {"--preview", "--preview-setup"}.intersection(sys.argv):
    from pixora_runtime import ensure_gui
    ensure_gui()

from PySide6.QtCore import QLocale, QSettings, Qt, QTimer, QUrl, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFontComboBox, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QSpinBox, QTreeWidget,
    QStackedWidget, QVBoxLayout, QWidget,
)

import folder_colors
from folder_panel import FolderPanel
import pixora_theme as theme
import pixora_actions as actions
import pixora_preview
from pixora_controls import Controls
import pixora_runtime as runtime
from pixora_packages import APP_ICON, KITTY_EXTRA_FILES, LAUNCHER, LAUNCHER_ICON, LAZYVIM, NVIM, P10K
from pixora_review import Review
from pixora_i18n import ENGLISH, EXTRA_NOTES, NOTES, system_language
from pixora_setup import Setup
from pixora_progress import progress
import pixora_maintenance as maintenance
from pixora_browser import Browser
import pixora_personal_data as personal_data
from pixora_personal import ColorPanel, Configuration, Schedule, review_changes

PAGES = [
    ("Hintergrund", "Hintergrund", "preferences-desktop-wallpaper"),
    ("Startbild", "Plasma-Start", "start-here-kde"),
    ("Farben", "Farbschema", "preferences-desktop-color"),
    ("Anwendungsstil", "Anwendungsstil", "preferences-desktop-theme-applications"),
    ("Plasma-Stil", "Plasma-Stil", "plasma"),
    ("Konsole", "Terminalprofil", "utilities-terminal"),
    ("Kitty", "Kitty-Farbschema", "kitty"),
    ("Alt + Tab", "Fensterumschalter", "preferences-system-windows"),
    ("Extras", "Neovim · LazyVim", "applications-utilities"),
    ("Symbole", "Symbole", "folder"),
    ("Pakete", "Pakete und Updates", "package-x-generic"),
]
KEYS = [None, "splash", "palette", "widget", "style", "terminal", "kitty", "switcher", "lazyvim", "icons", None]
WIDGET = KEYS.index("widget")
COLORS = KEYS.index("palette")
TERMINAL = KEYS.index("terminal")
SWITCHER = KEYS.index("switcher")
EXTRAS = KEYS.index("lazyvim")
ICONS = KEYS.index("icons")
PACKAGES = len(PAGES) - 1
NAVIGATION = (
    ("Aussehen", (0, COLORS, ICONS, KEYS.index("style"), WIDGET, 1, SWITCHER)),
    ("Programme", (TERMINAL, KEYS.index("kitty"), EXTRAS)),
    ("Verwaltung", (PACKAGES,)),
)
PHASES = ("Automatisch", "Morgen", "Tag", "Abend", "Nacht")
STYLE = """
QWidget {color:#f5ecdf;background:#211e29;font-size:14px}
QFrame#side, QFrame#side QLabel {background:#2d2936}
QLabel#brand {font: bold 23px 'DepartureMono Nerd Font';color:#ffda92}
QFrame#side QLabel#section {color:#bcb0ca;font-size:12px;font-weight:bold;padding:7px 0 2px 10px}
QLabel#title {font-size:23px;font-weight:bold}
QLabel#note {color:#c4b9ce}
QLabel#status {color:#8fd3ff}
QPushButton, QComboBox, QSpinBox {background:#393346;border:1px solid #625565;
    border-radius:4px;padding:8px 12px; min-height:19px}
QPushButton#nav {text-align:left;padding:6px 9px;border:0;border-left:3px solid transparent;background:#2d2936}
QPushButton:hover, QPushButton#nav:hover {background:#494058}
QPushButton#nav:checked {background:#365982;border-left:3px solid #fbb954;color:#fff1cd}
QPushButton#scheme:checked {background:#365982;border-color:#8fd3ff}
QPushButton#apply {background:#8fd3ff;color:#211e29;font-weight:bold;border:1px solid #8fd3ff}
QPushButton#apply:hover {background:#bde6ff}
QPushButton:disabled {color:#968ca2}
QPushButton#apply:disabled {background:#393346;color:#b1a6bd;border-color:#625565}
QPushButton:focus, QComboBox:focus, QSpinBox:focus {border-color:#fbb954}
QFrame#side QComboBox {padding:6px 8px}
QComboBox QAbstractItemView {background:#2d2936;selection-background-color:#365982}
QCheckBox {spacing:8px}
QCheckBox::indicator {width:16px;height:16px;border:1px solid #867991;border-radius:3px;background:#211e29}
QCheckBox::indicator:checked {border-color:#70dacf;image:url("CHECK_ICON")}
QCheckBox::indicator:focus {border-color:#fbb954}
QPushButton#remove {color:#ffaba5;border-color:#985e68}
QPushButton#remove:disabled {color:#968ca2;border-color:#625565}
QTreeWidget {border:1px solid #51485b;outline:none}
QTreeWidget::item {padding:5px}
QTreeWidget#components::item {padding:3px 8px}
QTreeWidget#components::item:hover:!selected {background:#302b3a}
QTreeWidget::item:selected, QMenu::item:selected {background:#365982}
QHeaderView::section {background:#393346;padding:6px;border:0;text-align:left}
QMenu {background:#2d2936;border:1px solid #625565}
QMenu::item {padding:8px 18px}
""".replace("CHECK_ICON", str(theme.ROOT / "pixora/scalable/actions/dialog-ok.svg"))


def label(text, style="note"):
    widget = QLabel(text)
    widget.setObjectName(style)
    widget.setWordWrap(True)
    widget.setTextFormat(Qt.PlainText)
    return widget


def combo(items):
    box = QComboBox()
    for title, value in items:
        box.addItem(title, value)
    return box


class Manager(QMainWindow):
    def __init__(self, preview=False, settings=None):
        super().__init__()
        self.preview = preview
        self.settings = settings or QSettings(QSettings.IniFormat, QSettings.UserScope, "pixora", "theme-manager")
        self.system_code = system_language(QLocale.system().uiLanguages())
        self.captions = []
        self.message = ("",)
        self.saved_keys = set()
        self.drafts = set()
        self.screen_numbers = {}
        self.include = {}
        self.components = None
        self.groups = {}
        self.managed_components = ()
        self.available = None
        self.use_online = False
        self.setWindowTitle("Pixora Theme Manager")
        self.setWindowIcon(QIcon(str(APP_ICON)))
        self.resize(930, 680)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        sidebar = QFrame()
        sidebar.setObjectName("side")
        sidebar.setFixedWidth(204)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(12, 16, 12, 14)
        nav.setSpacing(2)
        brand = QHBoxLayout()
        brand.setContentsMargins(8, 0, 0, 0)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(32, 32))
        brand.addWidget(logo)
        brand.addWidget(label("PIXORA", "brand"), 1)
        nav.addLayout(brand)
        nav.addWidget(label("   Theme Manager"))
        self.buttons = QButtonGroup(self)
        for i, (name, _, icon) in enumerate(PAGES):
            asset = next((theme.ROOT / "pixora/scalable").glob(f"*/{icon}.svg"), None)
            button = QPushButton(QIcon(str(asset)) if asset else QIcon.fromTheme(icon), "  " + name)
            button.setObjectName("nav")
            button.setIconSize(QSize(21, 21))
            button.setCheckable(True)
            self.buttons.addButton(button, i)
        for title, pages in NAVIGATION:
            category = self.caption(title)
            category.setObjectName("section")
            nav.addWidget(category)
            for page in pages:
                nav.addWidget(self.buttons.button(page))
        self.package_nav = self.buttons.button(PACKAGES)
        nav.addStretch()
        self.presets = QPushButton()
        menu = QMenu(self.presets)
        self.preset_actions = []
        for title, slot in [
                ("Auswahl anwenden …", lambda: self.review("all", self.preset())),
                ("Konfiguration laden …", lambda: Configuration(self).import_file()),
                ("Konfiguration exportieren …", lambda: Configuration(self).export_file()),
                ("Nur Design exportieren …", self.export_preset)]:
            action = menu.addAction(title)
            action.triggered.connect(slot)
            self.preset_actions.append((action, title))
        menu.addSeparator()
        for key, title in (("terminal", "Konsole einbeziehen"), ("kitty", "Kitty einbeziehen")):
            action = menu.addAction(title)
            action.setCheckable(True)
            self.include[key] = action
            self.preset_actions.append((action, title))
        self.presets.setMenu(menu)
        nav.addWidget(self.presets)
        nav.addSpacing(6)
        self.language = combo([(f"System ({self.system_code.upper()})", "system"),
                               ("Deutsch", "de"), ("English", "en")])
        preference = "de" if preview else self.settings.value("language", "system")
        self.language.setCurrentIndex(max(0, self.language.findData(preference)))
        language_label = self.caption("Sprache")
        language_label.setBuddy(self.language)
        nav.addWidget(language_label)
        nav.addWidget(self.language)
        layout.addWidget(sidebar)
        body = QVBoxLayout()
        body.setContentsMargins(24, 20, 28, 22)
        body.setSpacing(14)
        layout.addLayout(body, 1)
        heading = QHBoxLayout()
        self.title = label("", "title")
        heading.addWidget(self.title, 1)
        self.example = self.caption("Interaktive Vorschau")
        self.example.setObjectName("note")
        heading.addWidget(self.example)
        self.schedule = maintenance.button(heading, "", lambda: self.open_tool(Schedule))
        self.dolphin = maintenance.button(heading, "", self.toggle_dolphin)
        self.browse = maintenance.button(heading, "", lambda: self.open_tool(Browser))
        self.setup_button = maintenance.button(heading, "", self.setup)
        self.more = QPushButton()
        heading.addWidget(self.more)
        menu = QMenu(self.more)
        self.more.setMenu(menu)
        self.refresh_packages = menu.addAction("", lambda: self.review("install"))
        self.full = menu.addAction("", self.activate)
        menu.addSeparator()
        self.diagnostics = menu.addAction("", self.diagnose)
        self.backups = menu.addAction("", lambda: self.open_tool(maintenance.Backups))
        self.recover = menu.addAction("", lambda: self.review("recover"))
        menu.addSeparator()
        self.remove = menu.addAction("", lambda: self.review("remove"))
        body.addLayout(heading)
        self.sources = QWidget()
        sources = QHBoxLayout(self.sources)
        sources.setContentsMargins(0, 0, 0, 0)
        source_label = self.caption("Quelle")
        sources.addWidget(source_label)
        self.source = QComboBox()
        self.local_source = label("")
        sources.addWidget(self.local_source, 1)
        source_label.setBuddy(self.source)
        self.source.currentIndexChanged.connect(self.switch_source)
        sources.addWidget(self.source, 1)
        self.online = maintenance.button(sources, "", lambda: self.open_tool(maintenance.Updates))
        body.addWidget(self.sources)
        self.view = QStackedWidget()
        self.view.setFixedHeight(264)
        self.scene = QQuickWidget()
        self.scene.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.view.addWidget(self.scene)
        self.inventory = QTreeWidget()
        self.inventory.setObjectName("components")
        self.inventory.setRootIsDecorated(False)
        self.inventory.setColumnCount(3)
        self.inventory.setIconSize(QSize(20, 20))
        self.inventory.header().setStretchLastSection(False)
        self.inventory.header().setSectionResizeMode(QHeaderView.Stretch)
        self.inventory.itemActivated.connect(lambda *_: self.open_tool(maintenance.Details))
        self.view.addWidget(self.inventory)
        self.active_style = ("keep", None)
        self.controls = Controls()
        self.view.addWidget(self.controls)
        self.editor = QLabel()
        self.editor.setAlignment(Qt.AlignCenter)
        self.editor.setStyleSheet("background:#191621")
        self.view.addWidget(self.editor)
        body.addWidget(self.view)
        self.note = label("")
        body.addWidget(self.note)
        self.forms = QStackedWidget()
        body.addWidget(self.forms, 1)
        self.options = {}
        for i in range(len(PAGES)):
            panel = QWidget()
            form = QFormLayout(panel)
            form.setContentsMargins(0, 0, 0, 0)
            form.setHorizontalSpacing(18)
            form.setVerticalSpacing(10)
            self.forms.addWidget(panel)
            if i == 0:
                self.mode = combo([(name, n) for n, name in enumerate(PHASES)])
                self.animate = QCheckBox()
                self.panorama = QCheckBox("Panorama")
                self.animate.setChecked(True)
                self.screens = QHBoxLayout()
                self.screens.setSpacing(22)
                self.targets = {}
                form.addRow(self.caption("Tageszeit"), self.mode)
                form.addRow(self.caption("Bildschirme"), self.screens)
                toggles = QHBoxLayout()
                toggles.setSpacing(22)
                toggles.addWidget(self.panorama)
                toggles.addWidget(self.animate)
                form.addRow(self.caption("Darstellung"), toggles)
                self.mode.currentIndexChanged.connect(self.refresh_scene)
                self.animate.toggled.connect(self.refresh_scene)
                self.panorama.toggled.connect(self.refresh_scene)
            elif i == WIDGET:
                self.app_style = combo([("", "keep"), ("Pixora Dusk (Kvantum)", "kvantum"), ("Breeze", "Breeze")])
                self.accent = combo([("", "auto"), *[(key[6:], key) for key in actions.ACCENTS]])
                self.plugin = label("")
                form.addRow(self.caption("Stil"), self.app_style)
                form.addRow(self.caption("Akzent"), self.accent)
                form.addRow("Kvantum", self.plugin)
            elif i == TERMINAL:
                self.fontbox = QFontComboBox()
                self.fontbox.setFontFilters(QFontComboBox.MonospacedFonts)
                self.fontbox.setCurrentFont(QFont("DepartureMono Nerd Font"))
                self.sizebox = QSpinBox()
                self.sizebox.setRange(7, 32)
                self.sizebox.setValue(10)
                self.sample = label("", "status")
                form.addRow(self.caption("Schrift"), self.fontbox)
                form.addRow(self.caption("Punktgröße"), self.sizebox)
                form.addRow(self.caption("Beispiel"), self.sample)
                self.fontbox.currentFontChanged.connect(self.font_preview)
                self.sizebox.valueChanged.connect(self.font_preview)
                self.font_preview()
            elif KEYS[i] == "kitty":
                self.variant = combo([("Pixora Dusk", "classic"), ("Plum", "plum"),
                                      ("Graphite", "graphite"), ("Espresso", "espresso")])
                self.variant.currentIndexChanged.connect(self.render_preview)
                self.variant.activated.connect(lambda: self.drafts.add(KEYS.index("kitty")))
                form.addRow(self.caption("Farbschema"), self.variant)
                self.terminal_samples = []
                samples = QHBoxLayout()
                for text, fg, bg in [
                    ("Aktiver Tab", "active_tab_foreground", "active_tab_background"),
                    ("Inaktiver Tab", "inactive_tab_foreground", "inactive_tab_background"),
                    ("Auswahl", "selection_foreground", "selection_background"),
                    ("Cursor", "cursor_text_color", "cursor"),
                ]:
                    swatch = self.caption(text)
                    swatch.setAlignment(Qt.AlignCenter)
                    self.terminal_samples.append((swatch, fg, bg))
                    samples.addWidget(swatch)
                form.addRow("Kitty", samples)
                bar = QHBoxLayout()
                bar.setSpacing(0)
                self.bar_sample = [QLabel(t) for t in (" INSERT ", "  lake.lua", " 12:7 ", " 19:12 ")]
                for n, part in enumerate(self.bar_sample):
                    bar.addWidget(part, int(n == 1))
                form.addRow("Neovim", bar)
            elif i == EXTRAS:
                self.extra = combo([("Neovim · LazyVim", "lazyvim"), ("", "kitty_nvim"),
                                    ("", "kitty_style"), ("", "kitty_tabs"), ("Powerlevel10k · Dusk", "p10k")])
                self.extra.currentIndexChanged.connect(lambda: self.select(EXTRAS))
                form.addRow("Extra", self.extra)
                self.first_label, self.second_label = QLabel(), QLabel()
                self.scheme_path = label("")
                self.plugin_path = label("")
                form.addRow(self.first_label, self.scheme_path)
                form.addRow(self.second_label, self.plugin_path)
            elif i == COLORS:
                self.colors = ColorPanel(self, form)
                self.options[i] = self.colors.scheme
            elif i == ICONS:
                self.folders = FolderPanel(form, self.view, self)
                for field in (self.folders.style, self.folders.drives, self.folders.presets, *self.folders.fields):
                    field.activated.connect(lambda: self.drafts.add(ICONS))
                for check in (self.folders.original, self.folders.linked):
                    check.clicked.connect(lambda: self.drafts.add(ICONS))
            elif i != PACKAGES:
                choices = {
                    1: [("Pixora Dawn", "org.pixora.dusk"), ("Breeze", "org.kde.breeze.desktop")],
                    KEYS.index("style"): [("Pixora Dusk", "pixora-dusk"), ("Breeze", "default")],
                    SWITCHER: [("Pixora Dusk", "org.pixora.dusk"), ("Vorschauraster", "thumbnail_grid")],
                }
                self.options[i] = combo(choices[i])
                form.addRow(self.caption(PAGES[i][1]), self.options[i])
        self.status = label("", "status")
        body.addWidget(self.status)
        buttons = QHBoxLayout()
        self.undo = QPushButton()
        self.color_restore = QMenu(self.undo)
        for title, key in (("Farbschema zurücksetzen", "palette"), ("Akzent zurücksetzen", "accent_color")):
            action = self.color_restore.addAction(title)
            action.triggered.connect(lambda checked=False, k=key: self.review("restore", keys=[k]))
            self.preset_actions.append((action, title))
        self.apply = QPushButton()
        self.apply.setObjectName("apply")
        self.undo.clicked.connect(lambda: self.execute(True))
        self.apply.clicked.connect(lambda: self.execute(False))
        buttons.addWidget(self.undo)
        self.details = maintenance.button(buttons, "", lambda: self.open_tool(maintenance.Details))
        self.deactivate = maintenance.button(buttons, "", self.deactivate_component)
        self.uninstall = maintenance.button(buttons, "", self.uninstall_component, "remove")
        self.inventory.currentItemChanged.connect(self.component_actions)
        buttons.addStretch()
        buttons.addWidget(self.apply)
        body.addLayout(buttons)
        for index, box in self.options.items():
            box.activated.connect(lambda _, page=index: self.drafts.add(page))
            box.currentIndexChanged.connect(self.render_preview)
        self.app_style.currentIndexChanged.connect(self.render_preview)
        self.accent.currentIndexChanged.connect(self.render_preview)
        self.sizebox.valueChanged.connect(self.render_preview)
        self.fontbox.currentFontChanged.connect(self.render_preview)
        self.sizebox.valueChanged.connect(lambda: self.drafts.add(TERMINAL))
        self.fontbox.currentFontChanged.connect(lambda: self.drafts.add(TERMINAL))
        self.mode.activated.connect(lambda: self.drafts.add(0))
        self.panorama.clicked.connect(lambda: self.drafts.add(0))
        self.animate.clicked.connect(lambda: self.drafts.add(0))
        self.buttons.idClicked.connect(self.select)
        self.language.currentIndexChanged.connect(self.change_language)
        self.retranslate()
        if not preview:
            self.read_choices()
        self.select(0)
        if not preview:
            maintenance.automatic(self)

    def diagnose(self):
        from pixora_diagnostics import Diagnostics
        self.open_tool(Diagnostics)

    def integration_enabled(self, key):
        try:
            return not self.preview and personal_data.managed(*personal_data.service_entries()[key])
        except maintenance.ERRORS:
            return False

    def toggle_dolphin(self):
        try:
            if review_changes(self, dolphin=not self.integration_enabled("dolphin")):
                self.page_text(ICONS)
                self.show_status("Dolphin neu öffnen, um das Kontextmenü zu aktualisieren.")
        except maintenance.ERRORS as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))

    def open_tool(self, dialog, **options):
        if self.preview:
            return
        try:
            tool = dialog(self, **options)
            tool.exec()
            tool.deleteLater()
        except maintenance.ERRORS as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))

    def read_choices(self):
        try:
            self.variant.setCurrentIndex(max(0, self.variant.findData(theme.read("variant"))))
        except (RuntimeError, ValueError, OSError):
            pass
        for index, box in self.options.items():
            try:
                position = box.findData(theme.read(KEYS[index]))
                box.setCurrentIndex(max(0, position))
            except (RuntimeError, ValueError, OSError, subprocess.SubprocessError):
                # Page selection reports the detailed error without blocking the other pages.
                continue

    def caption(self, text):
        widget = QLabel()
        self.captions.append((widget, text))
        return widget

    def translate(self, text):
        return ENGLISH.get(text, text) if self.english else text

    def change_language(self):
        if not self.preview:
            self.settings.setValue("language", self.language.currentData())
        self.retranslate()
        self.render_preview()

    def retranslate(self):
        code = self.language.currentData()
        self.english = (self.system_code if code == "system" else code) == "en"
        self.folders.retranslate()
        self.presets.setText(self.translate("Konfiguration"))
        self.more.setText(self.translate("Weitere Aktionen"))
        self.colors.retranslate()
        self.browse.setText(("Symbole durchsuchen …", "Browse icons …")[self.english])
        self.details.setText("Details …")
        self.online.setText(("Online-Updates …", "Online updates …")[self.english])
        self.deactivate.setText(("Deaktivieren …", "Deactivate …")[self.english])
        self.uninstall.setText(("Deinstallieren …", "Uninstall …")[self.english])
        self.backups.setText(("Sicherungsverlauf …", "Backup history …")[self.english])
        self.diagnostics.setText(("Diagnose und Reparatur …", "Diagnostics and repair …")[self.english])
        for action, title in self.preset_actions:
            action.setText(self.translate(title))
        self.setup_button.setText(self.translate("Komponenten wählen …"))
        self.recover.setText(self.translate("Sicherung wiederherstellen …"))
        self.remove.setText(self.translate("Lokale Installation entfernen …"))
        self.language.setAccessibleName(self.translate("Sprache"))
        for index, (name, _, _) in enumerate(PAGES):
            self.buttons.button(index).setText("  " + self.translate(name))
        maintenance.update_caption(self)
        for widget, text in self.captions:
            widget.setText(self.translate(text))
        for index, phase in enumerate(PHASES):
            self.mode.setItemText(index, self.translate(phase))
        self.animate.setText(self.translate("Animationen"))
        self.panorama.setToolTip(self.translate("Für ein Panorama alle beteiligten Bildschirme auswählen."))
        self.dolphin.setToolTip(self.translate("Einzelne Ordner über das Kontextmenü in Dolphin einfärben."))
        self.sample.setText("pixora  ~/Projects  ❯  ls --color" if self.english else "pixora  ~/Projekte  ❯  ls --color")
        self.app_style.setItemText(0, self.translate("Aktuellen Stil behalten"))
        self.accent.setItemText(0, self.translate("Wie unter Farben"))
        self.options[SWITCHER].setItemText(1, self.translate("Vorschauraster"))
        self.extra.setItemText(1, self.translate("Kitty · Deckkraft für Neovim"))
        self.extra.setItemText(2, self.translate("Kitty · Darstellung"))
        self.extra.setItemText(3, self.translate("Kitty · Tableiste"))
        self.undo.setText(self.translate("Vorherige Einstellung"))
        self.page_text(self.forms.currentIndex())
        self.show_status(*self.message)

    def page_text(self, index):
        self.title.setText(self.translate(PAGES[index][1]))
        self.example.setVisible(COLORS < index < EXTRAS)
        self.schedule.setVisible(index == COLORS)
        self.dolphin.setVisible(index == ICONS)
        if index == COLORS:
            self.schedule.setText(self.translate("Zeitplan aktiv …" if self.integration_enabled("automatic")
                                                 else "Zeitplan …"))
        if index == ICONS:
            self.dolphin.setText(self.translate("Dolphin-Menü entfernen …" if self.integration_enabled("dolphin")
                                                else "Dolphin-Menü hinzufügen …"))
        self.browse.setVisible(index == ICONS)
        self.sources.setVisible(index == PACKAGES)
        self.setup_button.setVisible(index == PACKAGES)
        self.more.setVisible(index == PACKAGES)
        self.details.setVisible(index == PACKAGES)
        self.note.setText(NOTES[index][int(self.english)])
        if index == 0:
            self.wallpaper_note()
        if index == EXTRAS:
            key = self.extra.currentData()
            self.title.setText(self.extra.currentText())
            self.note.setText(EXTRA_NOTES.get(key, NOTES[index])[int(self.english)])
            self.first_label.setText({"lazyvim": self.translate("Farbschema"), "p10k": "Zsh"}.get(key, "Kitty"))
            self.second_label.setText({"lazyvim": "LazyVim", "kitty_nvim": "Watcher",
                                       "kitty_style": self.translate("Stil"), "kitty_tabs": "Python",
                                       "p10k": "Powerlevel10k"}[key])
        packages = index != 0 and KEYS[index] is None
        self.forms.setVisible(not packages)
        self.note.setMinimumHeight(2 * self.note.fontMetrics().lineSpacing() if packages else 0)
        self.undo.setVisible(not packages)
        self.deactivate.setVisible(packages)
        self.uninstall.setVisible(packages)
        if packages:
            self.component_actions()
        self.undo.setMenu(None)
        self.undo.setText(self.translate("Vorherige Einstellung"))
        if index == COLORS:
            self.color_undo_text()
        if not packages:
            self.apply.show()
            self.apply.setText(self.translate("Übernehmen"))

    def color_undo_text(self):
        saved = self.saved_keys.intersection(("palette", "accent_color"))
        self.undo.setMenu(self.color_restore if len(saved) == 2 else None)
        title = ("Akzent zurücksetzen" if saved == {"accent_color"} else
                 "Farbschema zurücksetzen" if saved == {"palette"} else "Vorherige Einstellung")
        self.undo.setText(self.translate(title))

    def show_status(self, text="", *values):
        self.message = (text, *values)
        translated = self.translate(text)
        if values:
            translated = translated.format(*(folder_colors.describe(value, self.english)
                                              if isinstance(value, tuple) else self.translate(value)
                                              for value in values))
        self.status.setText(translated)
        self.status.setVisible(self.forms.currentIndex() != PACKAGES or bool(translated))

    def update_actions(self):
        index = self.forms.currentIndex()
        if index == 0:
            selected = [ident for ident, box in self.targets.items() if box.isChecked()]
            self.apply.setEnabled(bool(selected))
            self.undo.setEnabled(any(f"screen-{ident}" in self.saved_keys for ident in selected))
            if not selected:
                self.show_status("Mindestens einen Bildschirm auswählen.")
            else:
                self.show_status()
        elif index == WIDGET:
            choice = self.app_style.currentData()
            self.apply.setEnabled(choice == "Breeze" or (choice == "kvantum" and actions.kvantum_available()))
            self.undo.setEnabled(bool(self.saved_keys.intersection(("widget", "kvantum"))))
        elif index == COLORS:
            self.color_undo_text()
            self.undo.setEnabled(bool(self.saved_keys.intersection(("palette", "accent_color"))))
            self.apply.setEnabled(self.colors.color != self.colors.original or
                                  self.colors.scheme.currentData() != self.colors.active)
        elif index == EXTRAS:
            packages = theme.packages()
            key = self.extra.currentData()
            if key == "lazyvim":
                paths = packages.destination(NVIM), packages.destination(LAZYVIM)
            elif key == "p10k":
                paths = theme.zshrc_path(), packages.destination(P10K)
            else:
                paths = (packages.kitty / "kitty.conf", packages.destination(KITTY_EXTRA_FILES[key]) if key in KITTY_EXTRA_FILES
                         else "Powerline · Cursor 80 ms · Blur 12")
            for field, value in zip((self.scheme_path, self.plugin_path), paths):
                path = str(value)
                field.setText(field.fontMetrics().elidedText(path, Qt.ElideMiddle, 510))
                field.setToolTip(path)
            if key == "kitty_style":
                self.plugin_path.setToolTip(theme.KITTY_EXTRAS[key])
            undo = actions.build("restore", keys=[key])
            self.undo.setEnabled(bool(undo.changes or undo.files) and not undo.errors)
            plan = actions.build("apply", keys=[key])
            pending = bool(plan.changes) or any(item.action in ("add", "replace") for item in plan.files)
            self.apply.setEnabled(pending and not plan.errors)
            if plan.errors:
                issue = plan.errors[0]
                if not Path(issue).is_absolute():
                    self.show_status(issue)
                elif issue == str(packages.kitty / "kitty.conf") and not Path(issue).is_file():
                    self.show_status("Lege zuerst eine kitty.conf an.")
                else:
                    self.show_status("Deine Datei bleibt erhalten. Prüfe {}.", Path(issue).name)
            elif key == "p10k":
                self.show_status("Dusk für die nächste Zsh einrichten." if pending else "Powerlevel10k · Dusk eingerichtet")
            elif key != "lazyvim":
                self.show_status("Kitty nach dem Übernehmen neu starten." if pending else "Kitty · Eingerichtet")
            elif pending:
                self.show_status("Pixora Dusk für LazyVim einrichten.")
            else:
                self.show_status("LazyVim · Pixora Dusk eingerichtet")
        elif index != PACKAGES:
            self.apply.setEnabled(True)
            self.undo.setEnabled(KEYS[index] in self.saved_keys or (KEYS[index] == "kitty" and "variant" in self.saved_keys))

    def font_preview(self):
        self.sample.setStyleSheet(f'font: {self.sizebox.value()}pt "{self.fontbox.currentFont().family()}"')

    def preview_palette(self):
        key = self.variant.currentData()
        p = pixora_preview.terminal(True, key)
        for swatch, fg, bg in self.terminal_samples:
            swatch.setStyleSheet(f"color:{p[fg]}; background:{p[bg]}; padding:7px")
        panel = p["tab_bar_background"]
        accent = p["color2" if key == "espresso" else "color6"]
        mode = (accent, panel) if key == "graphite" else (panel, accent)
        clock = (p["active_tab_foreground"], panel if key == "graphite" else p["active_tab_background"])
        colors = [mode, (p["foreground"], panel), (p["inactive_tab_foreground"], panel), clock]
        if key == "classic":
            colors = [(panel, p["color2"]), (panel, p["url_color"]), (p["color2"], panel), (panel, p["color2"])]
        for label, (fg, bg) in zip(self.bar_sample, colors):
            label.setStyleSheet(f"font-family:monospace; color:{fg}; background:{bg}; padding:5px")

    def render_preview(self):
        index = self.forms.currentIndex()
        if index == EXTRAS and self.extra.currentData() == "kitty_style":
            index = KEYS.index("kitty")
        if index == ICONS:
            self.scene.setSource(QUrl())
            self.folders.refresh()
            return
        if index == PACKAGES or (index == EXTRAS and self.extra.currentData() not in ("kitty_tabs", "p10k")):
            self.scene.setSource(QUrl())
            return
        try:
            if index == WIDGET:
                self.scene.setSource(QUrl())
                available = actions.kvantum_available()
                self.app_style.model().item(1).setEnabled(available)
                self.plugin.setText(self.translate("Installiert · Qt 6" if available else
                    "Für den Pixora-Stil Kvantum für Qt 6 installieren und den Manager neu starten."))
                choice = self.app_style.currentData()
                self.accent.setEnabled(choice == "kvantum" and available)
                preset = self.preset()
                automatic = actions.selected_accent(dict(preset, accent="auto"))
                self.accent.setItemText(0, self.translate("Wie unter Farben") + " · " + automatic[6:])
                style, accent = self.active_style if choice == "keep" or (choice == "kvantum" and not available) else (
                    choice, actions.selected_accent(preset))
                native = self.controls.display(style, accent, self.english)
                if runtime.IMAGE and style != "keep" and not native:
                    self.plugin.setText(("Vereinfachte Vorschau · KDE verwendet den installierten Stil.",
                                         "Simplified preview · KDE uses the installed style.")[self.english])
                self.update_actions()
                return
            if index == KEYS.index("kitty"):
                self.preview_palette()
            pixora_preview.update(self.scene, index, self.options, self.english,
                                  self.fontbox.currentFont().family(), self.sizebox.value(), self.variant.currentData(),
                                  self.extra.currentData())
            if index == COLORS:
                self.colors.redraw()
            self.refresh_scene()
        except (RuntimeError, ValueError, OSError, KeyError) as exc:
            self.scene.setSource(QUrl())
            self.show_status(str(exc))

    def wallpaper_note(self):
        if self.mode.currentData() == 0:
            self.note.setText(NOTES[0][int(self.english)])
        else:
            self.note.setText(self.translate("Diese Tageszeit bleibt den ganzen Tag sichtbar."))

    def refresh_scene(self):
        item = self.scene.rootObject()
        if item and self.forms.currentIndex() == 0:
            self.wallpaper_note()
            item.setProperty("mode", self.mode.currentIndex())
            item.setProperty("panorama", self.panorama.isChecked())
            item.setProperty("animate", self.animate.isChecked())

    def load_screens(self):
        while self.screens.count():
            self.screens.takeAt(0).widget().deleteLater()
        self.targets.clear()
        self.screen_numbers.clear()
        rows = ([dict(id=n, screen=n, plugin=theme.CYCLE, panorama=True, mode=0, animate=True)
                 for n in range(2)] if self.preview else theme.desktops())
        for row in rows:
            if row["screen"] < 0:
                continue
            check = QCheckBox("Monitor " + str(row["screen"] + 1))
            active = row["plugin"] == theme.CYCLE
            check.setChecked(active or "PixoraDuskPanorama" in row.get("image", ""))
            self.screen_numbers[row["id"]] = row["screen"]
            check.clicked.connect(lambda: self.drafts.add(0))
            check.toggled.connect(self.update_actions)
            self.targets[row["id"]] = check
            self.screens.addWidget(check)
        active = next((row for row in rows if row["plugin"] == theme.CYCLE), None)
        if active:
            self.mode.setCurrentIndex(active["mode"])
            self.panorama.setChecked(active["panorama"])
            self.animate.setChecked(active["animate"])
        elif sum(c.isChecked() for c in self.targets.values()) == 2:
            self.panorama.setChecked(True)

    def select(self, index):
        self.buttons.button(index).setChecked(True)
        self.forms.setCurrentIndex(index)
        self.page_text(index)
        self.show_status()
        self.apply.setEnabled(False)
        self.undo.setEnabled(False)
        self.saved_keys.clear()
        self.forms.setMaximumHeight(self.forms.currentWidget().sizeHint().height()
                                    if index in (EXTRAS, PACKAGES) else self.maximumHeight())
        editor = index == EXTRAS and self.extra.currentData() in ("lazyvim", "kitty_nvim")
        if editor:
            variant = self.variant.currentData()
            image = "kde/neovim.png" if variant == "classic" else f"extras/lazyvim/neovim-{variant}.png"
            self.editor.setPixmap(QPixmap(str(theme.ROOT / image)).scaledToHeight(302, Qt.SmoothTransformation))
        if index == PACKAGES:
            self.view.setMinimumHeight(260)
            self.view.setMaximumHeight(self.maximumHeight())
        else:
            self.view.setFixedHeight(312 if editor else 224 if index == ICONS else 264)
        self.view.setCurrentWidget({PACKAGES: self.inventory, WIDGET: self.controls, ICONS: self.folders.preview,
                                    EXTRAS: self.editor if editor else self.scene}.get(index, self.scene))
        if index != WIDGET:
            self.render_preview()
        try:
            if index == 0:
                if 0 not in self.drafts:
                    self.load_screens()
                self.refresh_scene()
            elif index == PACKAGES:
                self.groups = {}
                for control in (self.sources, self.details, self.refresh_packages, self.full,
                                self.recover, self.remove, self.backups):
                    control.setEnabled(False)
                packages = theme.packages()
                self.components = packages.selection()
                maintenance.inventory(self, packages)
                for control in (self.sources, self.details, self.remove, self.backups):
                    control.setEnabled(True)
                self.recover.setEnabled(any("recent" in entry for entry in packages.entries.values()))
                maintenance.update_caption(self)
            elif index == WIDGET:
                active = theme.read("widget")
                self.active_style = ("Breeze" if active.casefold() == "breeze" else "keep", None)
                if active.casefold() in ("kvantum", "kvantum-dark"):
                    variant = theme.read("kvantum")
                    if variant in actions.ACCENTS and actions.kvantum_available():
                        self.active_style = ("kvantum", variant)
                    if variant != theme.MISSING:
                        active += " · " + variant
                self.render_preview()
                self.show_status("Aktiv · {}", "KDE-Standard" if active == theme.MISSING else active)
            elif KEYS[index] == "kitty":
                active = theme.read("kitty")
                current = next((v for v in theme.KITTY_PALETTES if active == theme.kitty_block(v)), None)
                if current:
                    position = self.variant.findData(current)
                    if index not in self.drafts:
                        self.variant.setCurrentIndex(position)
                    self.show_status("Aktiv · {}", self.variant.itemText(position))
                else:
                    self.show_status("Kitty verwendet die bisherige Farbauswahl.")
            elif index != EXTRAS and KEYS[index]:
                active = theme.read(KEYS[index])
                if index == COLORS:
                    self.colors.load(active)
                if index == ICONS and (choice := folder_colors.selection(active)):
                    if index not in self.drafts:
                        self.folders.load(choice)
                    active = choice
                if index == TERMINAL and active.startswith("Pixora") and "/" not in active:
                    profile = theme.DATA / "konsole" / active
                    if profile.is_file():
                        font = QFont()
                        if font.fromString(theme.run("kreadconfig6", "--file", str(profile),
                                                   "--group", "Appearance", "--key", "Font")):
                            if TERMINAL not in self.drafts:
                                self.fontbox.setCurrentFont(font)
                                self.sizebox.setValue(font.pointSize())
                                self.drafts.discard(TERMINAL)
                            active = f"Pixora · {font.family()} {font.pointSize()} pt"
                if index in self.options and self.options[index].findData(active) >= 0:
                    box = self.options[index]
                    position = box.findData(active)
                    if index not in self.drafts:
                        box.setCurrentIndex(position)
                    active = "Vorschauraster" if active == "thumbnail_grid" else box.itemText(position)
                self.show_status("Aktiv · {}", "KDE-Standard" if active == theme.MISSING else active)
            self.saved_keys = set(theme.history())
            self.update_actions()
            if index == PACKAGES:
                self.component_actions()
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            if index == PACKAGES and not self.details.isEnabled():
                self.inventory.clear()
                self.groups = {}
            self.show_status(str(exc))

    def switch_source(self):
        self.use_online = self.source.currentData() == "online"
        maintenance.fill(self)

    def component_actions(self):
        if self.forms.currentIndex() != PACKAGES:
            return
        current = self.inventory.currentItem()
        key = current.data(0, Qt.UserRole) if current else None
        can_restore = bool(maintenance.restore_keys(key, self.saved_keys))
        managed = key in self.managed_components
        self.deactivate.setEnabled(can_restore)
        self.uninstall.setEnabled(managed)
        self.deactivate.setVisible(can_restore)
        self.uninstall.setVisible(managed)
        self.deactivate.setToolTip(self.translate("Gespeicherte Einstellungen wiederherstellen." if can_restore else
                                                  "Keine früheren Einstellungen gespeichert."))
        self.uninstall.setToolTip(self.translate("Nur von Pixora verwaltete Dateien können entfernt werden."))
        self.apply.setEnabled(False)
        if key in self.groups:
            maintenance.component_action(self, key)

    def deactivate_component(self):
        key = self.inventory.currentItem().data(0, Qt.UserRole)
        if key == "plasma" and self.integration_enabled("automatic"):
            self.show_status("Bitte zuerst unter „Farben“ den Zeitplan ausschalten.")
            return
        keys = maintenance.restore_keys(key, self.saved_keys)
        if keys:
            self.review("restore", keys=keys)

    def uninstall_component(self):
        key = self.inventory.currentItem().data(0, Qt.UserRole)
        maintenance.review_component(self, (key,), "uninstall")

    def inventory_text(self):
        maintenance.fill(self)
        self.refresh_packages.setEnabled(self.components != ())
        self.refresh_packages.setText(self.translate("Gespeicherte Auswahl lokal aktualisieren …" if self.components is not None
                                                     else "Standardpakete lokal installieren …"))
        self.full.setText(self.translate("Auswahl aktivieren …" if self.components is not None
                                         else "Pixora Dusk aktivieren …"))
        self.full.setEnabled(self.components is None or any(
            c in actions.ACTIVATION or c == "kvantum" for c in self.components))

    def preset(self):
        return dict(actions.BASE, **{KEYS[i]: box.currentData() for i, box in self.options.items()},
                    widget=self.app_style.currentData(), accent=self.accent.currentData(),
                    **{key: option.isChecked() for key, option in self.include.items()},
                    mode=self.mode.currentIndex(), panorama=self.panorama.isChecked(),
                    animate=self.animate.isChecked(), font=self.fontbox.currentFont().family(),
                    size=self.sizebox.value(), variant=self.variant.currentData(),
                    screens=[self.screen_numbers[k] for k, box in self.targets.items() if box.isChecked()])

    def activate(self):
        preset = self.preset()
        screens = preset["screens"]
        if not screens and 0 not in self.drafts:
            screens = list(self.screen_numbers.values())
        self.review("all", dict(actions.BASE, screens=screens, panorama=len(screens) > 1,
                                widget=preset["widget"], accent=preset["accent"], palette=preset["palette"],
                                variant=preset["variant"]))

    def first_run(self):
        if self.preview or self.settings.value("setupSeen", False, type=bool):
            return False
        if any((theme.STATE / filename).exists() for filename in ("components.json", "settings.json")):
            return False
        try:
            # Installing the application menu entry also creates a receipt.
            return not set(theme.packages().entries).difference({LAUNCHER, LAUNCHER_ICON})
        except (ValueError, OSError):
            return False

    def setup(self):
        if self.preview:
            return
        try:
            dialog = Setup(self)
            accepted = dialog.exec()
            self.settings.setValue("setupSeen", True)
            if not accepted:
                return
            if dialog.english != self.english:
                self.language.setCurrentIndex(self.language.findData("en" if dialog.english else "de"))
            self.select(PACKAGES)
            if dialog.finish_action == "manage":
                for index in range(self.inventory.topLevelItemCount()):
                    entry = self.inventory.topLevelItem(index)
                    key = entry.data(0, Qt.UserRole)
                    if key in self.managed_components or maintenance.restore_keys(key, self.saved_keys):
                        self.inventory.setCurrentItem(entry)
                        break
                self.inventory.setFocus()
                return
            if dialog.backup:
                self.show_status("Sicherung · {}", str(dialog.backup))
            else:
                self.show_status("Auswahl gespeichert. Die Komponenten sind installiert.")
            if dialog.finish_action == "activate":
                self.activate()
            elif dialog.finish_action == "settings":
                module = "kcm_icons" if dialog.plan.components == ("icons",) else "kcm_lookandfeel"
                subprocess.Popen([shutil.which("kcmshell6") or "systemsettings", module], env=runtime.HOST_ENV)
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))

    def export_preset(self):
        Configuration(self).export_file(basic=True)

    def load_preset(self, preset):
        actions.validate(preset)
        if not set(preset["screens"]).issubset(self.screen_numbers.values()):
            raise ValueError("Bildschirm nicht mehr verfügbar.")
        self.drafts.update([0, TERMINAL, KEYS.index("kitty"), *self.options])
        self.variant.setCurrentIndex(self.variant.findData(preset["variant"]))
        for key, option in self.include.items():
            option.setChecked(preset[key])
        for index, box in self.options.items():
            box.setCurrentIndex(box.findData(preset[KEYS[index]]))
        self.app_style.setCurrentIndex(self.app_style.findData(preset["widget"]))
        self.accent.setCurrentIndex(self.accent.findData(preset["accent"]))
        self.mode.setCurrentIndex(preset["mode"])
        self.panorama.setChecked(preset["panorama"])
        self.animate.setChecked(preset["animate"])
        self.fontbox.setCurrentFont(QFont(preset["font"]))
        self.sizebox.setValue(preset["size"])
        for ident, box in self.targets.items():
            box.setChecked(self.screen_numbers[ident] in preset["screens"])
        self.select(0)
        self.show_status("Geladen. Mit „Auswahl anwenden“ prüfen und aktivieren.")

    def execute(self, undo):
        index = self.forms.currentIndex()
        key = self.extra.currentData() if index == EXTRAS else KEYS[index]
        if undo:
            keys = [f"screen-{k}" for k, box in self.targets.items() if box.isChecked()] if index == 0 else [key]
            if index == WIDGET:
                keys = ["kvantum", "widget"]
            if index == COLORS:
                keys = [k for k in ("palette", "accent_color") if k in self.saved_keys]
            self.review("restore", keys=keys)
        elif index == COLORS:
            try:
                self.colors.apply(index)
            except maintenance.ERRORS as exc:
                QMessageBox.warning(self, "Pixora", self.translate(str(exc)))
        elif index == PACKAGES:
            current = self.inventory.currentItem()
            if current and self.apply.isEnabled():
                key = current.data(0, Qt.UserRole)
                if self.package_action == "details":
                    self.open_tool(maintenance.Details)
                elif self.package_action == "folder":
                    if not self.preview:
                        maintenance.open_folder(self, maintenance.protected_items(self, key)[0], self.english)
                elif self.package_action == "online":
                    self.open_tool(maintenance.Updates, download=True)
                else:
                    maintenance.review_component(self, (key,), self.package_action)
        else:
            self.review("apply", self.preset(), [key or "wallpaper"])

    def review(self, action, preset=None, keys=()):
        if self.preview:
            return
        try:
            folders = self.folders.selection() if action == "apply" and keys == ["icons"] else None
            dialog = Review(self, actions.build(action, preset, keys, folders=folders, batch=action == "install"))
            if not dialog.exec():
                return
            with progress(self) as report:
                backup = actions.execute(dialog.plan, progress=report)
            index = self.forms.currentIndex()
            if action == "remove" or (action == "restore" and index == WIDGET):
                self.app_style.setCurrentIndex(0)
                self.accent.setCurrentIndex(0)
            if action == "remove" or (action == "restore" and "accent_color" in keys):
                self.colors.color = self.colors.original
            if action in ("all", "remove"):
                self.drafts.clear()
                self.read_choices()
                if action == "all":
                    for key, option in self.include.items():
                        option.setChecked(dialog.plan.preset[key])
                if index != 0 and (action == "remove" or dialog.plan.components is None
                                   or "wallpapers" in dialog.plan.components):
                    self.load_screens()
            elif not (action == "restore" and keys == ["accent_color"]):
                self.drafts.discard(index)
            self.select(index)
            if dialog.plan.skipped:
                maintenance.skipped_status(self, dialog.plan, backup)
            elif dialog.plan.version_only:
                self.show_status("Versionsstand gespeichert. Alle Dateien stimmen überein.")
            elif backup:
                self.show_status("Sicherung · {}", str(backup))
            else:
                self.show_status({"restore": "Vorherige Einstellung wiederhergestellt.",
                                  "recover": "Gesicherte Dateien wiederhergestellt.",
                                  "install": "Pakete installiert.", "remove": "Entfernung abgeschlossen."
                                 }.get(action, "Auswahl übernommen."))
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setDesktopFileName(Path(LAUNCHER).stem)
    app.setWindowIcon(QIcon(str(APP_ICON)))
    setup_preview = "--preview-setup" in sys.argv
    demo = "--preview" in sys.argv or setup_preview
    window = Manager(preview=demo)
    if not demo and ("--setup" in sys.argv or window.first_run()):
        # The assistant belongs to this manager. Only show one window on first launch.
        window.setup()
    window.show()
    if setup_preview:
        dialog = Setup(window)
        dialog.show()

        def capture_setup():
            dialog.grab().save(sys.argv[sys.argv.index("--preview-setup") + 1])
            app.quit()

        QTimer.singleShot(100, capture_setup)
    elif demo:
        window.animate.setChecked(False)
        window.mode.setCurrentIndex(3)
        def capture():
            window.grab().save(sys.argv[sys.argv.index("--preview") + 1])
            app.quit()
        # Allow the initial three-second automatic wallpaper transition to finish.
        QTimer.singleShot(3400, capture)
    sys.exit(app.exec())
