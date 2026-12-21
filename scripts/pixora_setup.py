"""First-run component picker and a read-only review before installation."""
import shutil
import subprocess

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout,
                               QLabel, QPushButton, QStackedWidget, QTreeWidget, QVBoxLayout, QWidget)

import pixora_actions as actions
import pixora_theme as theme
from pixora_i18n import ENGLISH
from pixora_packages import COMPONENTS, DEFAULT_SELECTION, LAUNCHER, ROOT
from pixora_progress import progress
from pixora_review import name, row


# Section order is independent of the order in which the assets are installed.
DESKTOP = {
    "icons": ("preferences-desktop-icons", "Symbole · Pixora, Dark und Accent", "Icons · Pixora, Dark and Accent"),
    "plasma": ("plasma", "Plasma-Stil, Farben und Startbild", "Plasma style, colors and splash"),
    "frames": ("preferences-system-windows", "Fensterrahmen", "Window frames"),
    "cursors": ("preferences-desktop-mouse", "Mauszeiger", "Cursors"),
    "wallpapers": ("preferences-desktop-wallpaper", "Hintergründe und Tageszyklus", "Wallpapers and day cycle"),
    "widgets": ("utilities-system-monitor", "Desktop-Widgets", "Desktop widgets"),
    "kvantum": ("preferences-desktop-theme-applications", "Kvantum · drei Stile", "Kvantum · three styles"),
}
EXTRAS = {
    "konsole": ("konsole", "Konsole · Profil und Farben", "Konsole · profile and colors"),
    "kitty": ("kitty", "Kitty · vier Farbpaletten", "Kitty · four palettes"),
    "nvim": ("nvim", "Neovim und Lualine", "Neovim and Lualine"),
    "lazyvim": ("vim", "LazyVim · Farbschema aktivieren", "LazyVim · enable color scheme"),
    "p10k": ("utilities-terminal", "Powerlevel10k · Profil kopieren", "Powerlevel10k · copy profile"),
    "mime": ("application-xml", "Dateitypen registrieren", "Register file types"),
}


def label(style="note"):
    text = QLabel()
    text.setObjectName(style)
    text.setTextFormat(Qt.PlainText)
    text.setWordWrap(True)
    return text


def button(slot, style=""):
    widget = QPushButton()
    widget.setAutoDefault(False)
    widget.setObjectName(style)
    widget.clicked.connect(slot)
    return widget


def component_icon(asset, size):
    source = QIcon(str(asset))
    if source.actualSize(size) == size:
        return source
    # QCheckBox aligns a narrow pixmap to the leading edge of its icon slot.
    icon = QIcon()
    for scale in (1, 2, 3):
        tile = QPixmap(size * scale)
        tile.fill(Qt.transparent)
        with QPainter(tile) as painter:
            source.paint(painter, tile.rect(), Qt.AlignCenter)
        tile.setDevicePixelRatio(scale)
        icon.addPixmap(tile)
    return icon


class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.art = QPixmap(str(ROOT / "kde/artwork/pixora-dusk-banner.png"))
        self.setFixedHeight(112)

    def paintEvent(self, event):
        image = self.art.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.FastTransformation)
        painter = QPainter(self)
        painter.drawPixmap((self.width() - image.width()) // 2, (self.height() - image.height()) // 2, image)
        painter.end()


def requirements(components):
    """Runtime tools are advisory. Installation prerequisites are checked in the plan."""
    keys = [key for c in components if c != "icons" for key in actions.ACTIVATION.get(c, ())]
    missing = list(actions.dependencies(keys))
    if "kvantum" in components and not actions.kvantum_available():
        missing.append("Kvantum (Qt 6)")
    for key, program in (("kitty", "kitty"), ("nvim", "nvim"), ("konsole", "konsole"), ("p10k", "zsh")):
        if key in components and not shutil.which(program):
            missing.append(program)
    return missing


def size_text(size, english):
    if not size:
        return "0 B"
    if size < 1024:
        return f"{size} B"
    divisor, unit = (1024, "KiB") if size < 1024**2 else (1024**2, "MiB")
    text = f"{size / divisor:.1f} {unit}"
    return text if english else text.replace(".", ",")


class Setup(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Pixora Dusk")
        self.setStyleSheet("""
            QFrame#group, QFrame#group QCheckBox, QFrame#group QLabel {background:#2d2936}
            QFrame#group {border:1px solid #494058;border-radius:6px}
            QFrame#group QCheckBox {padding:4px 2px;spacing:9px}
            QFrame#group QCheckBox:hover {background:#393346}
            QFrame#group QCheckBox:disabled {color:#b4a9bd}
            QCheckBox::indicator {width:16px;height:16px;border:1px solid #867991;border-radius:3px;background:#211e29}
            QCheckBox::indicator:checked {border-color:#70dacf;image:url("CHECK_ICON")}
            QCheckBox::indicator:focus {border-color:#fbb954}
            QLabel#groupTitle {font-weight:bold;color:#ffda92;padding-bottom:4px}
        """.replace("CHECK_ICON", str(ROOT / "pixora/scalable/actions/dialog-ok.svg")))
        self.resize(820, 650)
        self.plan = None
        self.backup = None
        self.checks = {}
        self.finish_action = "later"
        packages = None if parent.preview else theme.packages()
        self.initial = packages.selection() if packages else None
        existing = packages and (self.initial is not None or any(
            packages.destination(n).exists() for group in COMPONENTS.values() for n in group))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(Banner())
        content = QVBoxLayout()
        content.setContentsMargins(24, 16, 24, 20)
        content.setSpacing(12)
        outer.addLayout(content, 1)
        header = QHBoxLayout()
        self.title = label("title")
        header.addWidget(self.title, 1)
        self.language = QComboBox()
        self.language.addItems(["Deutsch", "English"])
        self.language.setCurrentIndex(int(parent.english))
        self.language.currentIndexChanged.connect(self.translate)
        header.addWidget(self.language)
        content.addLayout(header)
        self.pages = QStackedWidget()
        content.addWidget(self.pages, 1)
        self.choose = QWidget()
        self.pages.addWidget(self.choose)
        layout = QVBoxLayout(self.choose)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        shortcuts = QHBoxLayout()
        self.only_icons = button(lambda: self.pick(("icons",)))
        self.desktop = button(lambda: self.pick(DEFAULT_SELECTION))
        self.reset = button(lambda: self.pick(self.initial or ()))
        shortcuts.addWidget(self.only_icons)
        shortcuts.addWidget(self.desktop)
        shortcuts.addStretch()
        self.mode = QComboBox()
        for mode in ("update", "repair", "reinstall"):
            self.mode.addItem("", mode)
        self.mode.setVisible(bool(existing))
        shortcuts.addWidget(self.mode)
        shortcuts.addWidget(self.reset)
        layout.addLayout(shortcuts)
        groups = QHBoxLayout()
        groups.setSpacing(14)
        layout.addLayout(groups, 1)
        self.group_titles = []
        for options in (DESKTOP, EXTRAS):
            card = QFrame()
            card.setObjectName("group")
            panel = QVBoxLayout(card)
            panel.setContentsMargins(16, 12, 12, 12)
            panel.setSpacing(4)
            heading = label("groupTitle")
            self.group_titles.append(heading)
            panel.addWidget(heading)
            for key, (icon, _, _) in options.items():
                box = QCheckBox()
                asset = next((ROOT / "pixora/scalable").glob(f"*/{icon}.svg"), None)
                if asset:
                    box.setIconSize(QSize(20, 20))
                    box.setIcon(component_icon(asset, box.iconSize()))
                self.checks[key] = box
                box.toggled.connect(self.update_choice)
                panel.addWidget(box)
            panel.addStretch()
            groups.addWidget(card, 1)
        self.launcher = QCheckBox()
        self.launcher.setChecked(not packages or packages.inspect(LAUNCHER).action != "blocked")
        self.launcher.setToolTip(str(ROOT))
        layout.addWidget(self.launcher)
        self.mode.currentIndexChanged.connect(self.translate)
        self.review_page = QWidget()
        self.pages.addWidget(self.review_page)
        review = QVBoxLayout(self.review_page)
        review.setContentsMargins(0, 0, 0, 0)
        review.setSpacing(10)
        self.totals = label("status")
        review.addWidget(self.totals)
        self.files = QTreeWidget()
        self.files.setRootIsDecorated(False)
        self.files.setColumnCount(2)
        self.files.setColumnWidth(0, 183)
        self.files.setTextElideMode(Qt.ElideMiddle)
        review.addWidget(self.files)
        self.tools = label()
        review.addWidget(self.tools)
        self.finished_page = QWidget()
        self.pages.addWidget(self.finished_page)
        finish = QVBoxLayout(self.finished_page)
        finish.addStretch()
        self.summary = label("status")
        self.summary.setAlignment(Qt.AlignCenter)
        finish.addWidget(self.summary)
        self.details = label()
        self.details.setAlignment(Qt.AlignCenter)
        self.details.setTextInteractionFlags(Qt.TextSelectableByMouse)
        finish.addWidget(self.details)
        finish.addStretch()
        self.info = label()
        content.addWidget(self.info)
        buttons = QHBoxLayout()
        self.cancel = button(self.reject)
        self.back = button(self.go_back)
        self.settings = button(lambda: self.finish("settings"))
        self.settings.hide()
        self.next = button(self.proceed, "apply")
        buttons.addWidget(self.cancel)
        buttons.addStretch()
        buttons.addWidget(self.back)
        buttons.addWidget(self.settings)
        buttons.addWidget(self.next)
        content.addLayout(buttons)
        suggested = getattr(parent, "suggested_components", None)
        self.pick(suggested if suggested is not None else
                  self.initial if self.initial is not None else DEFAULT_SELECTION)
        self.translate()

    @property
    def english(self):
        return self.language.currentIndex() == 1

    def pick(self, components):
        for key, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(key in components)
            box.blockSignals(False)
        self.update_choice()

    def update_choice(self):
        lazy = self.checks["lazyvim"].isChecked()
        if lazy:
            self.checks["nvim"].setChecked(True)
        self.checks["nvim"].setEnabled(not lazy)
        self.next.setEnabled(any(box.isChecked() for box in self.checks.values()))

    def translate(self):
        en = self.english
        if self.pages.currentWidget() == self.finished_page:
            self.show_finish()
            return
        review = self.pages.currentIndex() == 1
        self.language.setAccessibleName(("Sprache", "Language")[en])
        self.title.setText(("2 / 3   Installation prüfen", "2 / 3   Review installation")[en] if review else
                           ("1 / 3   Pixora Dusk einrichten", "1 / 3   Set up Pixora Dusk")[en])
        self.launcher.setText(("Theme Manager ins Anwendungsmenü aufnehmen · Quellordner behalten",
                               "Add Theme Manager to the application menu · keep this folder")[en])
        self.mode.setAccessibleName(("Vorhandene Installation", "Existing installation")[en])
        for i, caption in enumerate((("Aktualisieren", "Update"), ("Reparieren", "Repair"),
                                     ("Neu installieren", "Reinstall"))):
            self.mode.setItemText(i, caption[en])
        self.only_icons.setText(("Nur Symbole", "Icons only")[en])
        self.desktop.setText("Desktop")
        self.reset.setText(("Gespeicherte Auswahl", "Saved selection")[en] if self.initial else
                           ("Alles abwählen", "Clear selection")[en])
        self.group_titles[0].setText(("Symbole und KDE Plasma", "Icons and KDE Plasma")[en])
        self.group_titles[1].setText(("Programme und Extras", "Applications and extras")[en])
        for key, (_, de, english) in (DESKTOP | EXTRAS).items():
            self.checks[key].setText(english if en else de)
        self.back.setText(("Zurück", "Back")[en])
        self.back.setVisible(review)
        self.cancel.setText(("Abbrechen", "Cancel")[en])
        self.next.setText(("Auswahl prüfen", "Review selection")[en])
        self.info.setText(("Updates verwenden diese Auswahl. Abwählen entfernt keine Dateien. "
                           "Du kannst den Desktop anschließend unter „Pakete“ aktivieren.",
                           "Updates use this selection. Unchecking a component keeps its files. "
                           "You can activate the desktop later under Packages.")[en])
        if self.mode.currentData() == "repair":
            self.info.setText(("Fehlende Dateien ergänzen und beschädigte verwaltete Pakete aus dieser Quelle wiederherstellen.",
                               "Add missing files and restore damaged managed packages from this source.")[en])
        elif self.mode.currentData() == "reinstall":
            self.info.setText(("Auch unveränderte verwaltete Pakete sichern und neu kopieren. Abgewählte Dateien bleiben erhalten.",
                               "Back up and recopy managed packages, including current ones. Unchecked files stay in place.")[en])
        if review:
            self.show_review()

    def go_back(self):
        self.pages.setCurrentIndex(0)
        self.plan = None
        self.translate()
        self.update_choice()

    def show_review(self):
        plan, en = self.plan, self.english
        count = len(plan.components)
        size = size_text(plan.install_bytes, en)
        backup = size_text(plan.backup_bytes, en)
        self.totals.setText((f"{count} ausgewählt   ·   Neue Daten ca. {size}   ·   Sicherung ca. {backup}",
                             f"{count} selected   ·   New data about {size}   ·   Backup about {backup}")[en])
        self.files.clear()
        self.files.setHeaderLabels(("Vorgang", "Ziel") if not en else ("Action", "Destination"))
        for error in plan.errors:
            entry = row(self.files, name("blocked", en), self.translated(error))
            entry.setForeground(0, QColor("#ffaba5"))
        for item in sorted(plan.files, key=lambda i: i.action == "same"):
            if item.action != "blocked":
                entry = row(self.files, name(item.action, en), str(item.path))
                if item.action == "replace":
                    entry.setForeground(0, QColor("#ffda92"))
        missing = requirements(plan.components)
        tools = []
        if set(plan.components).intersection(("plasma", "frames", "cursors", "wallpapers", "widgets")):
            tools.append("Plasma 6")
        for key, app in (("frames", "Aurorae"), ("kvantum", "Kvantum (Qt 6)"), ("konsole", "Konsole"),
                         ("kitty", "Kitty"), ("nvim", "Neovim"), ("lazyvim", "LazyVim"),
                         ("p10k", "Zsh / Powerlevel10k"), ("mime", "update-mime-database")):
            if key in plan.components:
                tools.append(app)
        text = (("Voraussetzungen · ", "Requirements · ")[en] + ", ".join(tools) if tools else
                ("Die Symbole funktionieren auch ohne Plasma.", "The icons also work without Plasma.")[en])
        if missing:
            text += ("\nZur Nutzung fehlen noch ", "\nMissing for activation or use · ")[en] + ", ".join(missing)
        if "mime" in plan.components:
            text += ("\nDie MIME-Regeln ändern die Dateierkennung.", "\nMIME rules change file type detection.")[en]
        if "lazyvim" in plan.components:
            text += (" LazyVim lädt Pixora beim nächsten Start.", " LazyVim will load Pixora at next start.")[en]
        self.tools.setText(text)
        changes = any(i.action in ("add", "replace") for i in plan.files)
        self.next.setText(("Installieren", "Install")[en] if changes else ("Auswahl speichern", "Save selection")[en])
        self.next.setEnabled(not plan.errors)
        if plan.errors:
            self.info.setText(("Konflikte zuerst beheben oder die Auswahl ändern. Lokale Überschreibungen bleiben erhalten.",
                               "Resolve conflicts or change the selection. Local overrides are preserved.")[en])
        elif plan.backup_bytes:
            self.info.setText(("Abweichende Dateien werden vor dem Ersetzen gesichert. Unter „Pakete“ kannst du sie wiederherstellen.",
                               "Different files will be backed up before replacement. Restore them from Packages.")[en])

    def translated(self, text):
        return ENGLISH.get(text, text) if self.english else text

    def show_finish(self):
        en = self.english
        self.pages.setCurrentWidget(self.finished_page)
        self.title.setText(("3 / 3   Einrichtung abgeschlossen", "3 / 3   Setup complete")[en])
        self.summary.setText("  ·  ".join(self.checks[c].text() for c in self.plan.components))
        lines = []
        if self.plan.launcher:
            lines.append(("Im Anwendungsmenü findest du den Pixora Theme Manager.",
                          "Find Pixora Theme Manager in the application menu.")[en])
        if self.backup:
            lines.append(("Sicherung", "Backup")[en] + " · " + str(self.backup))
        self.details.setText("\n\n".join(lines))
        self.info.setText(("Vor dem Aktivieren kannst du alle Änderungen prüfen.",
                           "Review changes before activating your selection.")[en])
        self.back.hide()
        self.settings.setVisible(bool(shutil.which("systemsettings") or shutil.which("kcmshell6")))
        self.settings.setText(("Systemeinstellungen", "System Settings")[en])
        self.next.setVisible(any(c in actions.ACTIVATION or c == "kvantum" for c in self.plan.components))
        self.next.setText(("Aktivierung prüfen", "Review activation")[en])
        self.cancel.setText(("Später", "Later")[en])
        self.cancel.setFocus()

    def finish(self, action):
        self.finish_action = action
        self.accept()

    def reject(self):
        if self.pages.currentWidget() == self.finished_page:
            self.finish("later")
        else:
            super().reject()

    def proceed(self):
        if self.parent().preview:
            return
        if self.pages.currentWidget() == self.finished_page:
            self.finish("activate")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            if self.pages.currentIndex() == 0:
                keys = [k for k, check in self.checks.items() if check.isChecked()]
                self.plan = actions.build("setup", keys=keys, mode=self.mode.currentData(),
                                          launcher=self.launcher.isChecked())
                self.pages.setCurrentIndex(1)
                self.translate()
                self.back.setFocus()
                return
            with progress(self) as report:
                self.backup = actions.execute(self.plan, progress=report)
            self.parent().suggested_components = None
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
            self.go_back()
            self.info.setText(self.translated(str(exc)))
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.show_finish()
