#!/usr/bin/env python3
"""Pixora desktop appearance manager for Plasma 6."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

from PySide6.QtCore import QIODevice, QSaveFile, QLocale, QSettings, Qt, QTimer, QUrl, QSize
from PySide6.QtGui import QFont, QIcon
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFontComboBox, QFormLayout,
    QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox, QPushButton, QSpinBox, QTreeWidget,
    QStackedWidget, QVBoxLayout, QWidget,
)

import pixora_theme as theme
import pixora_actions as actions
import pixora_preview
from pixora_controls import Controls
from pixora_packages import APP_ICON, LAUNCHER
from pixora_review import Review, name, row
from pixora_i18n import ENGLISH, NOTES, system_language

PAGES = [
    ("Tageszeiten", "Hintergrund", "preferences-desktop-wallpaper"),
    ("Startbild", "Plasma-Start", "start-here-kde"),
    ("Farben", "Farbschema", "preferences-desktop-color"),
    ("Anwendungsstil", "Anwendungsstil", "preferences-desktop-theme-applications"),
    ("Plasma-Stil", "Plasma-Stil", "system-search"),
    ("Konsole", "Terminalprofil", "utilities-terminal"),
    ("Kitty", "Kitty-Farbschema", "kitty"),
    ("Alt + Tab", "Fensterumschalter", "preferences-system-windows"),
    ("Pakete", "Installation", "arch-update"),
]
KEYS = [None, "splash", "palette", "widget", "style", "terminal", "kitty", "switcher", None]
WIDGET = KEYS.index("widget")
TERMINAL = KEYS.index("terminal")
SWITCHER = KEYS.index("switcher")
PACKAGES = len(PAGES) - 1
PHASES = ("Automatisch", "Morgen", "Tag", "Abend", "Nacht")
STYLE = """
QWidget {color:#f5ecdf;background:#211e29;font-size:14px}
QFrame#side, QFrame#side QLabel {background:#2d2936}
QLabel#brand {font: bold 23px 'DepartureMono Nerd Font';color:#ffda92}
QLabel#title {font-size:23px;font-weight:bold}
QLabel#note {color:#c4b9ce}
QLabel#status {color:#8fd3ff}
QPushButton, QComboBox, QSpinBox {background:#393346;border:1px solid #625565;
    border-radius:4px;padding:8px 12px; min-height:19px}
QPushButton#nav {text-align:left;padding:8px 10px;border:0;border-left:3px solid transparent;background:#2d2936}
QPushButton:hover, QPushButton#nav:hover {background:#494058}
QPushButton#nav:checked {background:#365982;border-left:3px solid #fbb954;color:#fff1cd}
QPushButton#apply {background:#8fd3ff;color:#211e29;font-weight:bold;border:1px solid #8fd3ff}
QPushButton#apply:hover {background:#bde6ff}
QPushButton:disabled {color:#968ca2}
QPushButton#apply:disabled {background:#393346;color:#b1a6bd;border-color:#625565}
QPushButton:focus, QComboBox:focus, QSpinBox:focus {border-color:#fbb954}
QFrame#side QComboBox {padding:6px 8px}
QComboBox QAbstractItemView {background:#2d2936;selection-background-color:#365982}
QCheckBox {spacing:8px}
QPushButton#remove {color:#ffaba5;border-color:#985e68}
QTreeWidget {border:1px solid #51485b;outline:none}
QTreeWidget::item {padding:5px}
QTreeWidget::item:selected, QMenu::item:selected {background:#365982}
QHeaderView::section {background:#393346;padding:6px;border:0;text-align:left}
QMenu {background:#2d2936;border:1px solid #625565}
QMenu::item {padding:8px 18px}
"""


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
        self.package_items = []
        self.setWindowTitle("Pixora Theme Manager")
        self.setWindowIcon(QIcon(str(APP_ICON)))
        self.resize(930, 666)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        sidebar = QFrame()
        sidebar.setObjectName("side")
        sidebar.setFixedWidth(204)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(14, 24, 14, 20)
        brand = QHBoxLayout()
        brand.setContentsMargins(8, 0, 0, 0)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(32, 32))
        brand.addWidget(logo)
        brand.addWidget(label("PIXORA", "brand"), 1)
        nav.addLayout(brand)
        nav.addWidget(label("   Theme Manager"))
        nav.addSpacing(14)
        self.buttons = QButtonGroup(self)
        for i, (name, _, icon) in enumerate(PAGES):
            asset = next((theme.ROOT / "pixora/scalable").glob(f"*/{icon}.svg"), None)
            button = QPushButton(QIcon(str(asset)) if asset else QIcon.fromTheme(icon), "  " + name)
            button.setObjectName("nav")
            button.setIconSize(QSize(21, 21))
            button.setCheckable(True)
            self.buttons.addButton(button, i)
            nav.addWidget(button)
        nav.addStretch()
        self.presets = QPushButton()
        menu = QMenu(self.presets)
        self.preset_actions = []
        for title, slot in [
                ("Auswahl anwenden …", lambda: self.review("all", self.preset())),
                ("Voreinstellung laden …", self.import_preset),
                ("Auswahl exportieren …", self.export_preset)]:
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
        nav.addSpacing(8)
        self.language = combo([(f"System ({self.system_code.upper()})", "system"),
                               ("Deutsch", "de"), ("English", "en")])
        preference = "de" if preview else self.settings.value("language", "system")
        self.language.setCurrentIndex(max(0, self.language.findData(preference)))
        language_label = self.caption("Sprache")
        language_label.setBuddy(self.language)
        nav.addWidget(language_label)
        nav.addWidget(self.language)
        nav.addSpacing(8)
        nav.addWidget(label("   KDE Plasma 6"))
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
        body.addLayout(heading)
        self.view = QStackedWidget()
        self.view.setFixedHeight(264)
        self.scene = QQuickWidget()
        self.scene.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.view.addWidget(self.scene)
        self.inventory = QTreeWidget()
        self.inventory.setRootIsDecorated(False)
        self.inventory.setColumnCount(2)
        self.inventory.setColumnWidth(0, 208)
        self.view.addWidget(self.inventory)
        self.active_style = ("keep", None)
        self.controls = Controls()
        self.view.addWidget(self.controls)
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
                palette = pixora_preview.terminal(True)
                samples = QHBoxLayout()
                for text, fg, bg in [
                    ("Aktiver Tab", "active_tab_foreground", "active_tab_background"),
                    ("Inaktiver Tab", "inactive_tab_foreground", "inactive_tab_background"),
                    ("Auswahl", "selection_foreground", "selection_background"),
                    ("Cursor", "cursor_text_color", "cursor"),
                ]:
                    swatch = self.caption(text)
                    swatch.setAlignment(Qt.AlignCenter)
                    swatch.setStyleSheet(f"color:{palette[fg]}; background:{palette[bg]}; padding:7px")
                    samples.addWidget(swatch)
                form.addRow("Pixora Dusk", samples)
            elif KEYS[i] is None:
                source = QLabel()
                source.setTextFormat(Qt.PlainText)
                source.setText(source.fontMetrics().elidedText(str(theme.ROOT), Qt.ElideMiddle, 420))
                source.setToolTip(str(theme.ROOT))
                form.addRow(self.caption("Quelle"), source)
                self.full = QPushButton()
                self.full.clicked.connect(self.activate)
                form.addRow(self.full)
                self.remove = QPushButton()
                self.remove.setObjectName("remove")
                self.remove.clicked.connect(lambda: self.review("remove"))
                form.addRow(self.remove)
            else:
                choices = {
                    1: [("Pixora Dawn", "org.pixora.dusk"), ("Breeze", "org.kde.breeze.desktop")],
                    2: [(name, name.replace(" ", "")) for name in
                        ("Pixora Dusk", "Pixora Ember", "Pixora Mint", "Breeze Dark")],
                    KEYS.index("style"): [("Pixora Dusk", "pixora-dusk"), ("Breeze", "default")],
                    SWITCHER: [("Pixora Dusk", "org.pixora.dusk"), ("Vorschauraster", "thumbnail_grid")],
                }
                self.options[i] = combo(choices[i])
                form.addRow(self.caption(PAGES[i][1]), self.options[i])
                if i == 2:
                    self.swatches = QLabel()
                    form.addRow(self.caption("Akzente"), self.swatches)
                    self.options[i].currentIndexChanged.connect(self.colors)
                    self.colors()
        self.status = label("", "status")
        body.addWidget(self.status)
        buttons = QHBoxLayout()
        self.undo = QPushButton()
        self.apply = QPushButton()
        self.apply.setObjectName("apply")
        self.undo.clicked.connect(lambda: self.execute(True))
        self.apply.clicked.connect(lambda: self.execute(False))
        buttons.addWidget(self.undo)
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

    def read_choices(self):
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
        self.presets.setText(self.translate("Voreinstellungen"))
        for action, title in self.preset_actions:
            action.setText(self.translate(title))
        self.full.setText(self.translate("Pixora Dusk aktivieren …"))
        self.remove.setText(self.translate("Lokale Installation entfernen …"))
        if self.package_items:
            self.inventory_text()
        self.language.setAccessibleName(self.translate("Sprache"))
        for index, (name, _, _) in enumerate(PAGES):
            self.buttons.button(index).setText("  " + self.translate(name))
        for widget, text in self.captions:
            widget.setText(self.translate(text))
        for index, phase in enumerate(PHASES):
            self.mode.setItemText(index, self.translate(phase))
        self.animate.setText(self.translate("Animationen"))
        self.sample.setText("pixora  ~/Projects  ❯  ls --color" if self.english else "pixora  ~/Projekte  ❯  ls --color")
        self.app_style.setItemText(0, self.translate("Aktuellen Stil behalten"))
        self.accent.setItemText(0, self.translate("Wie unter Farben"))
        self.options[SWITCHER].setItemText(1, self.translate("Vorschauraster"))
        self.undo.setText(self.translate("Vorherige Einstellung"))
        self.page_text(self.forms.currentIndex())
        self.show_status(*self.message)

    def page_text(self, index):
        self.title.setText(self.translate(PAGES[index][1]))
        self.example.setVisible(1 < index < PACKAGES)
        self.note.setText(NOTES[index][int(self.english)])
        packages = index != 0 and KEYS[index] is None
        self.undo.setVisible(not packages)
        self.apply.setText(self.translate("Pakete aktualisieren" if packages else "Übernehmen"))

    def show_status(self, text="", *values):
        self.message = (text, *values)
        translated = self.translate(text)
        if values:
            translated = translated.format(*(self.translate(value) for value in values))
        self.status.setText(translated)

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
        else:
            self.apply.setEnabled(True)
            self.undo.setEnabled(KEYS[index] in self.saved_keys)

    def colors(self):
        values = [("#365982", "#8fd3ff"), ("#854539", "#fbb954"),
                  ("#24625d", "#70dacf"), ("#3daee9", "#eff0f1")]
        self.swatches.setText(" ".join(f'<span style="color:{c}; font-size:28px">████</span>'
                                      for c in values[self.options[2].currentIndex()]))

    def font_preview(self):
        self.sample.setStyleSheet(f'font: {self.sizebox.value()}pt "{self.fontbox.currentFont().family()}"')

    def render_preview(self):
        index = self.forms.currentIndex()
        if index == PACKAGES:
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
                if choice == "keep" or (choice == "kvantum" and not available):
                    self.controls.display(*self.active_style, self.english)
                else:
                    self.controls.display(choice, actions.selected_accent(preset), self.english)
                self.update_actions()
                return
            pixora_preview.update(self.scene, index, self.options, self.english,
                                  self.fontbox.currentFont().family(), self.sizebox.value())
            self.refresh_scene()
        except (RuntimeError, ValueError, OSError, KeyError) as exc:
            self.scene.setSource(QUrl())
            self.show_status(str(exc))

    def refresh_scene(self):
        item = self.scene.rootObject()
        if item and self.forms.currentIndex() == 0:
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
        self.view.setCurrentIndex(1 if index == PACKAGES else 2 if index == WIDGET else 0)
        if index != WIDGET:
            self.render_preview()
        try:
            if index == 0:
                if 0 not in self.drafts:
                    self.load_screens()
                self.refresh_scene()
            elif index == PACKAGES:
                self.package_items = theme.packages().install_plan()
                self.inventory_text()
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
                if active == theme.KITTY_BLOCK:
                    self.show_status("Aktiv · {}", "Pixora Dusk")
                else:
                    self.show_status("Kitty verwendet die bisherige Farbauswahl.")
            elif KEYS[index]:
                active = theme.read(KEYS[index])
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
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            self.show_status(str(exc))

    def inventory_text(self):
        self.inventory.clear()
        en = self.english
        self.inventory.setHeaderLabels(("Status", ("Paket / Programm", "Package / tool")[en]))
        missing = actions.dependencies([*actions.DESKTOP, *actions.OPTIONS, "wallpaper"])
        for tool in missing:
            row(self.inventory, ("Fehlt", "Missing")[en], tool)
        if not missing:
            row(self.inventory, ("Verfügbar", "Available")[en], ("KDE-Werkzeuge", "KDE tools")[en])
        kvantum = ("Verfügbar", "Available") if actions.kvantum_available() else ("Optional · fehlt", "Optional · missing")
        row(self.inventory, kvantum[en], "Kvantum (Qt 6)")
        for app in ("konsole", "kitty"):
            if not shutil.which(app):
                row(self.inventory, ("Optional · fehlt", "Optional · missing")[en], app)
        for item in sorted(self.package_items, key=lambda it: it.action == "same"):
            status = {"replace": ("Abweichend", "Different"), "add": ("Nicht installiert", "Not installed")}
            text = status[item.action][en] if item.action in status else name(item.action, en)
            row(self.inventory, text, item.name).setToolTip(1, str(item.path))

    def preset(self):
        return dict(actions.BASE, **{KEYS[i]: box.currentData() for i, box in self.options.items()},
                    widget=self.app_style.currentData(), accent=self.accent.currentData(),
                    **{key: option.isChecked() for key, option in self.include.items()},
                    mode=self.mode.currentIndex(), panorama=self.panorama.isChecked(),
                    animate=self.animate.isChecked(), font=self.fontbox.currentFont().family(),
                    size=self.sizebox.value(),
                    screens=[self.screen_numbers[k] for k, box in self.targets.items() if box.isChecked()])

    def activate(self):
        preset = self.preset()
        screens = preset["screens"]
        if not screens and 0 not in self.drafts:
            screens = list(self.screen_numbers.values())
        self.review("all", dict(actions.BASE, screens=screens, panorama=len(screens) > 1,
                                widget=preset["widget"], accent=preset["accent"], palette=preset["palette"]))

    def export_preset(self):
        path, _ = QFileDialog.getSaveFileName(self, self.translate("Auswahl exportieren …"), "Pixora.json", "JSON (*.json)")
        if not path:
            return
        try:
            content = json.dumps(actions.validate(self.preset()), indent=2).encode()
            out = QSaveFile(path)
            if not out.open(QIODevice.WriteOnly) or out.write(content) != len(content) or not out.commit():
                raise OSError(out.errorString())
            self.show_status("Voreinstellung gespeichert.")
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))

    def import_preset(self):
        path, _ = QFileDialog.getOpenFileName(self, self.translate("Voreinstellung laden …"), "", "JSON (*.json)")
        if not path:
            return
        try:
            self.load_preset(actions.load_preset(Path(path)))
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))

    def load_preset(self, preset):
        actions.validate(preset)
        if not set(preset["screens"]).issubset(self.screen_numbers.values()):
            raise ValueError("Bildschirm nicht mehr verfügbar.")
        self.drafts.update([0, TERMINAL, *self.options])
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
        key = KEYS[index]
        if undo:
            keys = [f"screen-{k}" for k, box in self.targets.items() if box.isChecked()] if index == 0 else [key]
            if index == WIDGET:
                keys = ["kvantum", "widget"]
            self.review("restore", keys=keys)
        elif index == PACKAGES:
            self.review("install")
        else:
            self.review("apply", self.preset(), [key or "wallpaper"])

    def review(self, action, preset=None, keys=()):
        if self.preview:
            return
        try:
            dialog = Review(self, actions.build(action, preset, keys))
            if not dialog.exec():
                return
            backup = actions.execute(dialog.plan)
            index = self.forms.currentIndex()
            if action == "remove" or (action == "restore" and index == WIDGET):
                self.app_style.setCurrentIndex(0)
                self.accent.setCurrentIndex(0)
            if action in ("all", "remove"):
                self.drafts.clear()
                self.read_choices()
                if action == "all":
                    for key, option in self.include.items():
                        option.setChecked(dialog.plan.preset[key])
                if index != 0:
                    self.load_screens()
            else:
                self.drafts.discard(index)
            self.select(index)
            if backup:
                self.show_status("Sicherung · {}", str(backup))
            else:
                self.show_status({"restore": "Vorherige Einstellung wiederhergestellt.",
                                  "install": "Pakete installiert.", "remove": "Entfernung abgeschlossen."
                                 }.get(action, "Auswahl übernommen."))
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            QMessageBox.warning(self, "Pixora", self.translate(str(exc)))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setDesktopFileName(Path(LAUNCHER).stem)
    app.setWindowIcon(QIcon(str(APP_ICON)))
    demo = "--preview" in sys.argv
    window = Manager(preview=demo)
    window.show()
    if demo:
        window.animate.setChecked(False)
        window.mode.setCurrentIndex(3)
        def capture():
            window.grab().save(sys.argv[sys.argv.index("--preview") + 1])
            app.quit()
        # Allow the initial three-second automatic wallpaper transition to finish.
        QTimer.singleShot(3400, capture)
    sys.exit(app.exec())
