#!/usr/bin/env python3
"""Pixora desktop appearance manager for Plasma 6."""
import subprocess
import sys

from PySide6.QtCore import Qt, QTimer, QUrl, QSize
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QFontComboBox, QFormLayout,
    QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QStackedWidget, QVBoxLayout, QWidget,
)

import pixora_theme as theme
import folder_colors
from folder_panel import FolderPanel

KDE = theme.ROOT / "kde"
PAGES = [
    ("Tageszeiten", "Hintergrund", "preferences-desktop-wallpaper"),
    ("Startbild", "Plasma-Start", "start-here-kde"),
    ("Farben", "Farbschema", "preferences-desktop-color"),
    ("KRunner", "Plasma-Stil", "system-search"),
    ("Konsole", "Terminalprofil", "utilities-terminal"),
    ("Alt + Tab", "Fensterumschalter", "preferences-system-windows"),
    ("Pakete", "Installation", "arch-update"),
    ("Symbole", "Ordner und Laufwerke", "folder"),
]
KEYS = [None, "splash", "palette", "style", "terminal", "switcher", None, "icons"]
STYLE = """
QWidget {color:#f5ecdf;background:#211e29;font-size:14px}
QFrame#side, QFrame#side QLabel {background:#2d2936}
QLabel#brand {font: bold 23px 'DepartureMono Nerd Font';color:#ffda92}
QLabel#title {font-size:23px;font-weight:bold}
QLabel#note {color:#c4b9ce}
QLabel#status {color:#8fd3ff}
QPushButton, QComboBox, QSpinBox {background:#393346;border:1px solid #625565;
    border-radius:4px;padding:8px 12px; min-height:19px}
QPushButton#nav {text-align:left;padding:10px;border:0;border-left:3px solid transparent;background:#2d2936}
QPushButton:hover, QPushButton#nav:hover {background:#494058}
QPushButton#nav:checked {background:#365982;border-left:3px solid #fbb954;color:#fff1cd}
QPushButton#apply {background:#8fd3ff;color:#211e29;font-weight:bold;border:1px solid #8fd3ff}
QPushButton#apply:hover {background:#bde6ff}
QPushButton:disabled {color:#968ca2}
QComboBox QAbstractItemView {background:#2d2936;selection-background-color:#365982}
QCheckBox {spacing:8px}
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
    def __init__(self, preview=False):
        super().__init__()
        self.preview = preview
        self.setWindowTitle("Pixora Theme Manager")
        self.setWindowIcon(QIcon(str(KDE / "plasma/look-and-feel/org.pixora.dusk/contents/splash/mark.svg")))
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
        nav.addWidget(label("  PIXORA", "brand"))
        nav.addWidget(label("   Theme Manager"))
        nav.addSpacing(24)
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
        nav.addWidget(label("   KDE Plasma 6"))
        layout.addWidget(sidebar)
        body = QVBoxLayout()
        body.setContentsMargins(24, 20, 28, 22)
        body.setSpacing(14)
        layout.addLayout(body, 1)
        self.title = label("", "title")
        body.addWidget(self.title)
        self.view = QStackedWidget()
        self.view.setFixedHeight(264)
        self.scene = QQuickWidget()
        self.scene.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignCenter)
        self.view.addWidget(self.scene)
        self.view.addWidget(self.picture)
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
                self.mode = combo([(name, n) for n, name in enumerate(
                    ("Automatisch", "Morgen", "Tag", "Abend", "Nacht"))])
                self.animate = QCheckBox("Animationen")
                self.panorama = QCheckBox("Panorama")
                self.animate.setChecked(True)
                self.screens = QHBoxLayout()
                self.targets = {}
                form.addRow("Tageszeit", self.mode)
                form.addRow("Bildschirme", self.screens)
                toggles = QHBoxLayout()
                toggles.addWidget(self.panorama)
                toggles.addWidget(self.animate)
                form.addRow("Darstellung", toggles)
                self.mode.currentIndexChanged.connect(self.refresh_scene)
                self.animate.toggled.connect(self.refresh_scene)
                self.panorama.toggled.connect(self.refresh_scene)
            elif i == 4:
                self.fontbox = QFontComboBox()
                self.fontbox.setFontFilters(QFontComboBox.MonospacedFonts)
                self.fontbox.setCurrentFont(QFont("DepartureMono Nerd Font"))
                self.sizebox = QSpinBox()
                self.sizebox.setRange(7, 32)
                self.sizebox.setValue(10)
                self.sample = label("pixora  ~/Projekte  ❯  ls --color", "status")
                form.addRow("Schrift", self.fontbox)
                form.addRow("Punktgröße", self.sizebox)
                form.addRow("Beispiel", self.sample)
                self.fontbox.currentFontChanged.connect(self.font_preview)
                self.sizebox.valueChanged.connect(self.font_preview)
                self.font_preview()
            elif i == 7:
                self.folders = FolderPanel(form, self.view)
            elif i == 6:
                form.addRow(label("Quelle\n" + str(theme.ROOT)))
            else:
                choices = {
                    1: [("Pixora Dawn", "org.pixora.dusk"), ("Breeze", "org.kde.breeze.desktop")],
                    2: [(name, name) for name in ["PixoraDusk", "PixoraEmber", "PixoraMint", "BreezeDark"]],
                    3: [("Pixora Dusk", "pixora-dusk"), ("Breeze", "default")],
                    5: [("Pixora Dusk", "org.pixora.dusk"), ("Vorschauraster", "thumbnail_grid")],
                }
                self.options[i] = combo(choices[i])
                form.addRow(PAGES[i][1], self.options[i])
                if i == 2:
                    self.swatches = QLabel()
                    form.addRow("Akzente", self.swatches)
                    self.options[i].currentIndexChanged.connect(self.colors)
                    self.colors()
        self.status = label("", "status")
        body.addWidget(self.status)
        buttons = QHBoxLayout()
        self.undo = QPushButton("Vorherige Einstellung")
        self.apply = QPushButton("Übernehmen")
        self.apply.setObjectName("apply")
        self.undo.clicked.connect(lambda: self.execute(True))
        self.apply.clicked.connect(lambda: self.execute(False))
        buttons.addWidget(self.undo)
        buttons.addStretch()
        buttons.addWidget(self.apply)
        body.addLayout(buttons)
        self.buttons.idClicked.connect(self.select)
        self.select(0)

    def colors(self):
        values = [("#365982", "#8fd3ff"), ("#854539", "#fbb954"),
                  ("#24625d", "#70dacf"), ("#3daee9", "#eff0f1")]
        self.swatches.setText(" ".join(f'<span style="color:{c}; font-size:28px">████</span>'
                                      for c in values[self.options[2].currentIndex()]))

    def font_preview(self):
        self.sample.setStyleSheet(f'font: {self.sizebox.value()}pt "{self.fontbox.currentFont().family()}"')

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
        rows = ([dict(id=n, screen=n, plugin=theme.CYCLE, panorama=True, mode=0, animate=True)
                 for n in range(2)] if self.preview else theme.desktops())
        for row in rows:
            if row["screen"] < 0:
                continue
            check = QCheckBox("Monitor " + str(row["screen"] + 1))
            active = row["plugin"] == theme.CYCLE
            check.setChecked(active or "PixoraDuskPanorama" in row.get("image", ""))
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
        self.title.setText(PAGES[index][1])
        self.note.setText([
            "Ab 05 Uhr Morgenlicht, ab 09 Uhr Tag, ab 17 Uhr Abend und ab 21 Uhr Nacht. Panorama verbindet Querformat links und Hochformat rechts.",
            "Pixora Dawn wird beim Start der Sitzung mit jeder Ladestufe heller. Die Vorschau zeigt Stufe vier von sechs.",
            "Die Akzentfarbe gilt für KDE-Anwendungen. Plasma und Kvantum verwenden teilweise eigene Farben.",
            "KRunner verwendet den Plasma-Stil. Die Auswahl ändert auch Startmenü, Systemleiste und Plasma-Widgets.",
            "Farbe und Schrift gelten für neue Konsole-Fenster. Bestehende Profile bleiben erhalten.",
            "Das Raster zeigt die geöffneten Fenster beim Wechsel mit Alt + Tab.",
            "Installiert die lokalen Pixora-Pakete und sichert abweichende Versionen vor der Aktualisierung. Die systemweite Anmeldung bleibt unverändert.",
            "Ordner und Laufwerke lassen sich unabhängig wählen. Mit Originalfarben behalten beide ihre eigenen Farben."
        ][index])
        self.undo.setVisible(index != 6)
        self.apply.setText("Pakete aktualisieren" if index == 6 else "Übernehmen")
        self.status.setText("")
        self.view.setCurrentIndex(0 if index < 2 else 1)
        if index < 2:
            source = ["plasma/wallpapers/org.pixora.daycycle/contents/ui/Daycycle.qml",
                      "plasma/look-and-feel/org.pixora.dusk/contents/splash/Splash.qml"][index]
            self.scene.setSource(QUrl.fromLocalFile(str(KDE / source)))
            if index == 1 and self.scene.rootObject():
                self.scene.rootObject().setProperty("stage", 4)
        elif index == 7:
            self.scene.setSource(QUrl())
            self.view.setCurrentWidget(self.folders.preview)
            self.folders.refresh()
        else:
            self.scene.setSource(QUrl())
            image = QPixmap(str(KDE / (["", "", "controls", "runner", "konsole", "switcher", "desktop"][index] + ".png")))
            self.picture.setPixmap(image.scaled(650, 264, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        try:
            if index == 0:
                self.load_screens()
                self.refresh_scene()
            elif KEYS[index]:
                active = theme.read(KEYS[index])
                if index == 7 and (choice := folder_colors.selection(active)):
                    style, pair, drives, linked = choice
                    self.folders.drives.setCurrentIndex(self.folders.drives.findData(drives))
                    self.folders.linked.setChecked(linked)
                    self.folders.style.setCurrentIndex(self.folders.style.findData(style))
                    self.folders.set_colors(pair)
                    colors = ("Originalfarben" if pair == folder_colors.ORIGINAL else
                              " · ".join(folder_colors.COLORS[c] for c in pair))
                    active = (f"Ordner {folder_colors.STYLES[style]} · {colors} · "
                              f"Laufwerke {folder_colors.STYLES[drives]}")
                if index == 4 and active.startswith("Pixora") and "/" not in active:
                    profile = theme.DATA / "konsole" / active
                    if profile.is_file():
                        font = QFont()
                        if font.fromString(theme.run("kreadconfig6", "--file", str(profile),
                                                   "--group", "Appearance", "--key", "Font")):
                            self.fontbox.setCurrentFont(font)
                            self.sizebox.setValue(font.pointSize())
                self.status.setText("Aktiv · " + ("KDE-Standard" if active == theme.MISSING else active))
                if index in self.options and self.options[index].findData(active) >= 0:
                    self.options[index].setCurrentIndex(self.options[index].findData(active))
            history = theme.history()
            self.undo.setEnabled(any(k.startswith("screen-") for k in history) if index == 0 else KEYS[index] in history)
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            self.status.setText(str(exc))

    def execute(self, undo):
        if self.preview:
            return
        index = self.forms.currentIndex()
        key = KEYS[index]
        ids = [k for k, box in self.targets.items() if box.isChecked()]
        try:
            if undo:
                keys = [f"screen-{n}" for n in ids] if index == 0 else [key]
                if not any(k in theme.history() for k in keys):
                    raise ValueError("Für diese Auswahl ist keine Sicherung vorhanden.")
                theme.restore(keys)
            elif index == 0:
                theme.wallpaper(ids, self.mode.currentIndex(), self.panorama.isChecked(), self.animate.isChecked())
            elif index == 7:
                self.folders.apply()
            elif index == 6:
                result = theme.run(str(theme.ROOT / "scripts/install-global-theme.sh"), "--update")
                self.status.setText(result)
                return
            elif index == 4:
                theme.change(key, theme.terminal_profile(self.fontbox.currentFont().family(), self.sizebox.value()))
            else:
                theme.change(key, self.options[index].currentData())
            self.select(index)
            self.status.setText("Vorherige Einstellung wiederhergestellt." if undo else "Auswahl übernommen.")
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            QMessageBox.warning(self, "Pixora", str(exc))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    demo = "--preview" in sys.argv
    window = Manager(preview=demo)
    window.show()
    if demo:
        window.animate.setChecked(False)
        window.mode.setCurrentIndex(3)
        def capture():
            window.grab().save(sys.argv[sys.argv.index("--preview") + 1])
            app.quit()
        QTimer.singleShot(800, capture)
    sys.exit(app.exec())
