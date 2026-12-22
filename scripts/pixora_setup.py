"""First-run component picker and a read-only review before installation."""
from pathlib import Path
import shutil
import subprocess

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout,
                               QLabel, QPushButton, QRadioButton, QSizePolicy, QStackedWidget,
                               QTreeWidget, QVBoxLayout, QWidget)

import pixora_actions as actions
import pixora_theme as theme
from pixora_i18n import ENGLISH
import pixora_runtime as runtime
from pixora_packages import COMPONENTS, DEFAULT_SELECTION, LAUNCHER, LAUNCHER_ICON, ROOT, blocked_components
from pixora_progress import progress
from pixora_review import TITLES, conflict_text, name, row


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
        self.setMinimumHeight(48)
        self.setMaximumHeight(112)

    def sizeHint(self):
        return QSize(0, 112)

    def paintEvent(self, event):
        image = self.art.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.FastTransformation)
        painter = QPainter(self)
        painter.drawPixmap((self.width() - image.width()) // 2, (self.height() - image.height()) // 2, image)
        painter.end()


class InstallChoice(QRadioButton):
    """A full clickable card with a few examples from the included artwork."""
    def __init__(self, examples):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumHeight(208)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(12)
        layout.addStretch()
        icons = QHBoxLayout()
        icons.setSpacing(14)
        icons.addStretch()
        for asset in examples:
            icon = QLabel()
            icon.setPixmap(QIcon(str(ROOT / "pixora/scalable" / asset)).pixmap(48, 48))
            icons.addWidget(icon)
        icons.addStretch()
        layout.addLayout(icons)
        self.heading = label("choiceTitle")
        self.description = label("")
        for text in (self.heading, self.description):
            text.setAlignment(Qt.AlignCenter)
            layout.addWidget(text)
        layout.addStretch()

    def describe(self, title, description):
        self.heading.setText(title)
        self.description.setText(description)
        self.setAccessibleName(title)
        self.setAccessibleDescription(description)

    def hitButton(self, pos):
        return self.rect().contains(pos)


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
            QRadioButton {background:#2d2936;border:2px solid #494058;border-radius:8px;padding:12px}
            QRadioButton:hover {background:#393346;border-color:#867991}
            QRadioButton:checked {background:#293c54;border-color:#8fd3ff}
            QRadioButton:focus {border-color:#fbb954}
            QRadioButton::indicator {width:18px;height:18px;border:1px solid #867991;
                border-radius:10px;background:#211e29;subcontrol-position:top right}
            QRadioButton::indicator:checked {border-color:#70dacf;image:url("CHECK_ICON")}
            QRadioButton QLabel {background:transparent}
            QLabel#choiceTitle {font-size:20px;font-weight:bold}
        """.replace("CHECK_ICON", str(ROOT / "pixora/scalable/actions/dialog-ok.svg")))
        available = self.screen().availableGeometry()
        self.resize(min(820, available.width()), min(650, available.height() - 40))
        self.plan = None
        self.skipped = ()
        self.backup = None
        self.checks = {}
        self.finish_action = "later"
        packages = None if parent.preview else theme.packages()
        self.initial = packages.selection() if packages else None
        existing = packages is not None and (self.initial is not None or any(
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
        self.overview = self.build_overview()
        self.components = self.build_components(existing)
        layout.addWidget(self.overview, 1)
        layout.addWidget(self.components, 1)
        menu = QVBoxLayout()
        menu.setSpacing(4)
        layout.addLayout(menu)
        self.launcher = QCheckBox()
        menu_files = (LAUNCHER, LAUNCHER_ICON) if runtime.IMAGE else (LAUNCHER,)
        items = [packages.inspect(n) for n in menu_files] if packages else []
        self.menu_blocked = next((item.path for item in items if item.action == "blocked"), None)
        self.menu_current = bool(items) and all(item.action == "same" for item in items)
        self.menu_exists = bool(items) and items[0].path.is_file()
        self.can_move = bool(runtime.IMAGE_STAT and not parent.preview and not self.menu_blocked)
        self.image_target = runtime.IMAGE
        if self.can_move:
            self.default_target = (Path.home() / "Applications").resolve() / runtime.IMAGE.name
            self.image_target = self.default_target
        offer_menu = self.menu_blocked is None and (not self.menu_current or self.can_move)
        self.launcher.setVisible(offer_menu)
        self.launcher.setChecked(offer_menu and not self.menu_exists)
        self.launcher.setToolTip(str(runtime.IMAGE or ROOT))
        menu.addWidget(self.launcher)
        self.launcher_hint = label()
        self.launcher_hint.setTextInteractionFlags(Qt.TextSelectableByMouse)
        location = QHBoxLayout()
        menu.addLayout(location)
        location.addWidget(self.launcher_hint, 1)
        self.folder = button(self.choose_folder)
        self.keep = button(self.toggle_move)
        location.addWidget(self.folder)
        location.addWidget(self.keep)
        self.launcher.toggled.connect(self.translate_launcher)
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
        self.manage = button(lambda: self.finish("manage"))
        self.has_installation = existing or bool(packages and (packages.entries or (theme.STATE / "settings.json").exists()))
        self.back = button(self.go_back)
        self.settings = button(lambda: self.finish("settings"))
        self.settings.hide()
        self.skip = button(lambda: self.proceed(skip=True), "apply")
        self.skip.hide()
        self.next = button(self.proceed, "apply")
        buttons.addWidget(self.cancel)
        buttons.addWidget(self.manage)
        buttons.addStretch()
        buttons.addWidget(self.back)
        buttons.addWidget(self.settings)
        buttons.addWidget(self.skip)
        buttons.addWidget(self.next)
        content.addLayout(buttons)
        suggested = getattr(parent, "suggested_components", None)
        self.pick(suggested if suggested is not None else
                  self.initial if self.initial is not None else DEFAULT_SELECTION)
        self.show_components(existing or suggested is not None)

    @property
    def english(self):
        return self.language.currentIndex() == 1

    def build_overview(self):
        overview = QWidget()
        quick = QVBoxLayout(overview)
        quick.setContentsMargins(0, 0, 0, 0)
        quick.setSpacing(16)
        choices = QHBoxLayout()
        choices.setSpacing(14)
        quick.addLayout(choices, 1)
        self.only_icons = InstallChoice(("places/folder.svg", "apps/firefox.svg", "apps/kate.svg"))
        self.desktop = InstallChoice(("apps/plasma.svg", "devices/video-display.svg",
                                      "apps/preferences-desktop-wallpaper.svg"))
        self.only_icons.clicked.connect(lambda: self.pick(("icons",)))
        self.desktop.clicked.connect(lambda: self.pick(DEFAULT_SELECTION))
        choices.addWidget(self.only_icons, 1)
        choices.addWidget(self.desktop, 1)
        more = QHBoxLayout()
        quick.addLayout(more)
        self.customize = button(lambda: self.show_components(True))
        self.hint = label()
        more.addWidget(self.customize)
        more.addWidget(self.hint, 1)
        return overview

    def build_components(self, existing):
        components = QWidget()
        details = QVBoxLayout(components)
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(12)
        shortcuts = QHBoxLayout()
        self.collapse = button(lambda: self.show_components(False))
        self.collapse.setVisible(not existing)
        self.icons_shortcut = button(self.only_icons.click)
        self.desktop_shortcut = button(self.desktop.click)
        self.reset = button(lambda: self.pick(self.initial or ()))
        shortcuts.addWidget(self.icons_shortcut)
        shortcuts.addWidget(self.desktop_shortcut)
        shortcuts.addStretch()
        shortcuts.addWidget(self.reset)
        shortcuts.addWidget(self.collapse)
        details.addLayout(shortcuts)
        groups = QHBoxLayout()
        groups.setSpacing(14)
        details.addLayout(groups, 1)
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
        return components

    def show_components(self, detailed):
        shown, hidden = (self.components, self.overview) if detailed else (self.overview, self.components)
        hidden.hide()
        shown.show()
        self.translate()
        if detailed:
            self.checks["icons"].setFocus()
        else:
            next((c for c in (self.only_icons, self.desktop) if c.isChecked()), self.customize).setFocus()

    def pick(self, components):
        for key, box in self.checks.items():
            box.blockSignals(True)
            box.setChecked(key in components)
            box.blockSignals(False)
        self.update_choice()

    def selected(self):
        return [key for key, box in self.checks.items() if box.isChecked()]

    def update_choice(self):
        lazy = self.checks["lazyvim"].isChecked()
        if lazy:
            self.checks["nvim"].setChecked(True)
        self.checks["nvim"].setEnabled(not lazy)
        self.next.setEnabled(bool(self.selected()))
        self.update_overview()

    def update_overview(self):
        selected = set(self.selected())
        # A custom selection may match neither card. Keep normal radio keyboard navigation.
        for card, keys in ((self.only_icons, {"icons"}), (self.desktop, set(DEFAULT_SELECTION))):
            card.setAutoExclusive(False)
            card.setChecked(selected == keys)
            card.setAutoExclusive(True)
        if self.only_icons.isChecked() or self.desktop.isChecked():
            self.hint.setText(("Einzelne Komponenten wählen oder Extras hinzufügen.",
                               "Choose individual components or add extras.")[self.english])
        else:
            self.hint.setText(("Eigene Auswahl · {} von {} Komponenten",
                               "Custom selection · {} of {} components")[self.english].format(len(selected), len(self.checks)))

    def choose_folder(self):
        start = self.image_target.parent
        chosen = QFileDialog.getExistingDirectory(self, self.folder.text(),
                                                  str(start if start.is_dir() else start.parent))
        if chosen:
            self.image_target = Path(chosen).resolve() / runtime.IMAGE.name
            self.translate_launcher()

    def toggle_move(self):
        self.image_target = self.default_target if self.image_target == runtime.IMAGE else runtime.IMAGE
        self.translate_launcher()

    def translate_launcher(self):
        en = self.english
        moving = self.can_move and self.launcher.isChecked()
        self.folder.setVisible(moving)
        self.keep.setVisible(moving and (self.image_target != runtime.IMAGE or self.default_target != runtime.IMAGE))
        self.launcher_hint.setVisible(self.launcher.isChecked() or self.launcher.isHidden())
        if self.menu_blocked:
            hint = ("Der Menüeintrag kann wegen eines Dateikonflikts nicht eingerichtet werden.",
                    "A file conflict prevents adding the menu entry.")[en]
            if self.menu_exists:
                hint = ("Der vorhandene Menüeintrag bleibt unverändert.",
                        "The existing menu entry will stay unchanged.")[en]
            if runtime.IMAGE:
                hint += (" Starte diese Version direkt über das AppImage.",
                         " Open the AppImage directly to use this version.")[en]
            self.launcher_hint.setText(hint)
            self.launcher_hint.setToolTip(str(self.menu_blocked))
            return
        if self.menu_current:
            caption = ("Speicherort des AppImage ändern", "Change AppImage location")
        elif self.menu_exists:
            caption = ("Menüeintrag für den Theme Manager aktualisieren", "Update the Theme Manager menu entry")
        else:
            caption = ("Theme Manager zum Anwendungsmenü hinzufügen", "Add Theme Manager to the application menu")
        self.launcher.setText(caption[en])
        if self.can_move:
            self.folder.setText(("Ordner wählen …", "Choose folder …")[en])
            if self.image_target != runtime.IMAGE:
                hint = ("AppImage verschieben nach", "Move AppImage to")[en]
                self.keep.setText(("Nicht verschieben", "Keep in place")[en])
            else:
                hint = ("AppImage bleibt am aktuellen Ort", "Keep AppImage at its current location")[en]
                self.keep.setText(("Nach ~/Applications", "Move to ~/Applications")[en])
        elif self.parent().preview:
            hint = ("Der Menüeintrag ist eine Verknüpfung. Pixora erstellt keine zweite Kopie des Managers.",
                    "The menu entry is a shortcut. Pixora does not create another copy of the manager.")[en]
        elif runtime.IMAGE:
            hint = ("Der Menüeintrag startet diese Datei direkt. Bitte nicht verschieben oder löschen.",
                    "The menu opens this file directly. Keep it at this location.")[en]
        else:
            hint = ("Der Menüeintrag benötigt den Pixora-Ordner. Bitte nicht verschieben oder löschen.",
                    "The menu entry needs the Pixora folder. Keep it in place.")[en]
        if not self.parent().preview:
            location = str(self.image_target or ROOT)
            if self.can_move and self.image_target.is_relative_to(Path.home()):
                location = "~/" + str(self.image_target.relative_to(Path.home()))
            self.launcher_hint.ensurePolished()
            width = self.width() - (422 if self.can_move else 96)
            hint += "\n" + self.launcher_hint.fontMetrics().elidedText(location, Qt.ElideMiddle, width)
        self.launcher_hint.setIndent(0 if self.launcher.isHidden() else 24)
        self.launcher_hint.setText(hint)
        self.launcher_hint.setToolTip(str(self.image_target or ROOT))
        self.launcher.setAccessibleDescription(hint)

    def translate(self):
        en = self.english
        self.translate_launcher()
        if self.pages.currentWidget() == self.finished_page:
            self.show_finish()
            return
        review = self.pages.currentIndex() == 1
        self.language.setAccessibleName(("Sprache", "Language")[en])
        if review:
            self.title.setText(("2 / 3   Installation prüfen", "2 / 3   Review installation")[en])
        elif self.overview.isHidden():
            self.title.setText(("1 / 3   Komponenten auswählen", "1 / 3   Choose components")[en])
        else:
            self.title.setText(("1 / 3   Was möchtest du installieren?", "1 / 3   What would you like to install?")[en])
        self.icons_shortcut.setText(("Nur Symbole", "Icons only")[en])
        self.desktop_shortcut.setText(("KDE-Desktop", "KDE desktop")[en])
        self.only_icons.describe(self.icons_shortcut.text(),
                                 ("Pixora, Pixora Dark und Pixora Accent. Die Symbole funktionieren auch ohne KDE Plasma.",
                                  "Pixora, Pixora Dark and Pixora Accent. The icons work without KDE Plasma too.")[en])
        self.desktop.describe(self.desktop_shortcut.text(),
                              ("Symbole, Plasma-Stil, Farben, Startbild, Fensterrahmen, Mauszeiger und Hintergründe.",
                               "Icons, Plasma style, colors, splash screen, window frames, cursors and wallpapers.")[en])
        self.customize.setText(("Auswahl anpassen …", "Customize …")[en])
        self.collapse.setText(("Zur Übersicht", "Overview")[en])
        self.update_overview()
        self.reset.setText(("Gespeicherte Auswahl", "Saved selection")[en] if self.initial else
                           ("Alles abwählen", "Clear selection")[en])
        self.group_titles[0].setText(("Symbole und KDE Plasma", "Icons and KDE Plasma")[en])
        self.group_titles[1].setText(("Programme und Extras", "Applications and extras")[en])
        for key, (_, de, english) in (DESKTOP | EXTRAS).items():
            self.checks[key].setText(english if en else de)
        self.back.setText(("Zurück", "Back")[en])
        self.back.setVisible(review)
        self.skip.hide()
        self.next.show()
        self.cancel.setText(("Abbrechen", "Cancel")[en])
        self.manage.setVisible(self.has_installation and not review)
        self.manage.setText(("Deaktivieren oder entfernen …", "Deactivate or uninstall …")[en])
        self.manage.setToolTip(("Öffnet die Paketverwaltung. Die aktuelle Auswahl wird nicht gespeichert.",
                                "Open Packages without saving this selection.")[en])
        self.next.setText(("Auswahl prüfen", "Review selection")[en])
        self.info.setText(("Pixora installiert oder aktualisiert die Auswahl. Abwählen löscht keine Dateien.",
                           "Pixora installs or updates your selection. Unchecking a component keeps its files.")[en])
        if not review and not self.overview.isHidden():
            self.info.setText(("Im nächsten Schritt prüfst du die Auswahl. Aktivieren kannst du sie nach der Installation.",
                               "Review your selection in the next step. You can activate it after installation.")[en])
        if review:
            self.show_review()

    def go_back(self):
        customize = self.plan and (self.plan.errors or self.skipped)
        self.pages.setCurrentIndex(0)
        self.plan = None
        self.skipped = ()
        if customize:
            self.show_components(True)
        else:
            self.translate()
        self.update_choice()

    def show_conflicts(self, blocked):
        plan, en = self.plan, self.english
        self.totals.setText(("Diese Komponenten bleiben unverändert.", "These components will stay unchanged.")[en])
        self.files.setHeaderLabels(("Komponente", "Grund") if not en else ("Component", "Reason"))
        self.files.setWordWrap(True)
        paths = set()
        reasons = {}
        for item in plan.files:
            if item.action != "blocked":
                continue
            owners = [TITLES[k][en] for k in blocked_components(blocked, (item,))]
            if owners:
                paths.add(str(item.path))
                reason = conflict_text(item, en)
                reasons.setdefault((", ".join(owners), reason), []).append(str(item.path))
        for (title, reason), affected in reasons.items():
            entry = row(self.files, title, reason)
            entry.setToolTip(1, "\n".join([reason, *affected]))
        other = [error for error in plan.errors if error not in paths]
        for error in other:
            row(self.files, ("Hinweis", "Notice")[en], self.translated(error))
        self.next.setEnabled(False)
        self.next.hide()
        self.back.setText(("Komponenten wählen", "Choose components")[en])
        self.tools.setText("")
        if other or len(blocked) == len(plan.components):
            self.info.setText(("Wähle andere Komponenten oder brich die Einrichtung ab.",
                               "Choose other components or cancel setup.")[en])
            return
        remaining = ", ".join(TITLES[k][en] for k in plan.components if k not in blocked)
        self.tools.setText(("Im nächsten Schritt prüfen · ", "Review next · ")[en] + remaining)
        self.info.setText(("Wenn du die Installation bestätigst, gilt die neue Auswahl auch für künftige Updates.",
                           "Once you confirm installation, your new selection also applies to future updates.")[en])
        title = TITLES[blocked[0]][en]
        self.skip.setText((f"Ohne {title} weiter", f"Continue without {title}")[en] if len(blocked) == 1 else
                          ("Übrige Auswahl prüfen", "Review remaining components")[en])
        self.skip.show()

    def show_review(self):
        plan, en = self.plan, self.english
        self.files.clear()
        blocked = blocked_components(plan.components, plan.files)
        if blocked:
            self.show_conflicts(blocked)
            return
        self.files.setWordWrap(False)
        count = len(plan.components)
        size = size_text(plan.install_bytes, en)
        backup = size_text(plan.backup_bytes, en)
        self.totals.setText((f"{count} ausgewählt   ·   Neue Daten ca. {size}   ·   Sicherung ca. {backup}",
                             f"{count} selected   ·   New data about {size}   ·   Backup about {backup}")[en])
        self.files.setHeaderLabels(("Vorgang", "Ziel") if not en else ("Action", "Destination"))
        if plan.move:
            entry = row(self.files, ("AppImage verschieben", "Move AppImage")[en], str(plan.move.target))
            entry.setToolTip(0, str(plan.move.source))
            for shortcut in plan.move.shortcuts:
                row(self.files, name("relink", en), str(shortcut.path))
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
        if self.skipped:
            text += ("\nAbgewählt, auch für künftige Updates · ", "\nDeselected, including for future updates · ")[en]
            text += ", ".join(TITLES[k][en] for k in self.skipped)
        self.tools.setText(text)
        if plan.move or any(i.action == "replace" for i in plan.files):
            self.next.setText(("Änderungen übernehmen", "Apply changes")[en])
        elif any(i.action == "add" for i in plan.files):
            self.next.setText(("Installieren", "Install")[en])
        else:
            self.next.setText(("Auswahl speichern", "Save selection")[en])
            self.info.setText(("Keine Dateien zu ändern. Pixora speichert die Auswahl für künftige Updates.",
                               "No files need changing. Pixora saves your selection for future updates.")[en])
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
        if self.plan.launcher or self.menu_current:
            lines.append(("Im Anwendungsmenü findest du den Pixora Theme Manager.",
                          "Find Pixora Theme Manager in the application menu.")[en])
            if runtime.IMAGE:
                lines.append(("Der Menüeintrag startet diese Datei. Bitte nicht verschieben oder löschen.",
                              "The menu opens this file. Keep it at this location.")[en] + "\n" + str(runtime.IMAGE))
                lines.extend(self.translated(w) for w in self.plan.warnings)
        elif runtime.IMAGE:
            lines.append(("Öffne das AppImage erneut, um den Theme Manager zu starten.",
                          "Open the AppImage again to start the Theme Manager.")[en])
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

    def proceed(self, *, skip=False):
        if self.parent().preview or (skip and self.skip.isHidden()):
            return
        if self.pages.currentWidget() == self.finished_page:
            self.finish("activate")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            if skip:
                self.skipped += blocked_components(self.plan.components, self.plan.files)
                self.pick([key for key in self.plan.components if key not in self.skipped])
            if self.pages.currentIndex() == 0 or skip:
                self.plan = actions.build("setup", keys=self.selected(), launcher=self.launcher.isChecked(),
                                          image_target=self.image_target)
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
