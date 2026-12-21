"""A live preview and a single explicit review for profiles and personal preferences."""
import json
from functools import lru_cache
from pathlib import Path
import subprocess

from PySide6.QtCore import QRect, QSettings, Qt, QTime
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QSlider, QTimeEdit, QVBoxLayout, QWidget)

import folder_colors
import pixora_actions as actions
import pixora_browser_data as browser
import pixora_personal_data as data
import pixora_preview
from pixora_review import Review, describe, name, row
import pixora_theme as theme

ERRORS = (ValueError, RuntimeError, OSError, subprocess.SubprocessError)


def current_accent():
    try:
        color = QColor(theme.accent_hex(theme.read("accent_color")))
        return color.name() if color.isValid() and color.alpha() else ""
    except ERRORS:
        return ""


@lru_cache(maxsize=6)
def scheme(palette):
    try:
        return pixora_preview.scheme(palette)
    except (OSError, KeyError, ValueError):
        return pixora_preview.scheme("PixoraDusk")


def schedule_summary(content):
    if content is None:
        return "—"
    values = data.validate_schedule(json.loads(content))
    return f'{values["day"]} Breeze Light · {values["night"]} {values["palette"]}'


class Comparison(QWidget):
    """The same sample window, split at a keyboard-accessible slider position."""
    def __init__(self, base, accent, en):
        super().__init__()
        self.setMinimumSize(495, 165)
        self.images = {}
        self.before = self.sample(base, accent)
        self.after = self.before
        self.position = 50
        self.title = ("Bilder", "Pictures")[en]
        self.icon = QPixmap(str(theme.ROOT / "pixora/16/places/folder-pictures.png"))

    def sample(self, preset, accent):
        # Match the local-time boundaries in Daycycle.qml.
        hour = QTime.currentTime().hour()
        automatic = 4 if hour < 5 else 1 if hour < 9 else 2 if hour < 17 else 3 if hour < 21 else 4
        phase = ("", "dawn", "day", "dusk", "night")[preset["mode"] or automatic]
        if phase not in self.images:
            path = pixora_preview.KDE / f"plasma/wallpapers/org.pixora.daycycle/contents/images/wide-{phase}.png"
            self.images[phase] = QPixmap(str(path))
        colors = dict(scheme(preset["palette"]))
        if accent:
            colors.update(highlight=accent, focus=accent,
                          selected="#211e29" if QColor(accent).lightness() > 130 else "#ffffff")
        return self.images[phase], colors

    def paintEvent(self, event):
        painter = QPainter(self)
        w, h = self.width(), self.height()
        split = w * self.position // 100
        x, y = w // 2 - 161, h // 2 - 57
        for (image, colors), left, width in ((self.before, 0, split), (self.after, split, w - split)):
            painter.setClipRect(left, 0, width, h)
            scaled = image.scaled(w, h, Qt.KeepAspectRatioByExpanding)
            painter.drawPixmap((w - scaled.width()) // 2, (h - scaled.height()) // 2, scaled)
            painter.fillRect(x - 1, y - 1, 324, 119, QColor("#211e29"))
            painter.fillRect(x, y, 322, 117, QColor(colors["window"]))
            painter.fillRect(x + 7, y + 34, 308, 76, QColor(colors["view"]))
            painter.setPen(QColor(colors["text"]))
            painter.drawText(x + 16, y + 22, "Dolphin")
            painter.fillRect(x + 285, y + 12, 20, 7, QColor(colors["focus"]))
            painter.fillRect(x + 14, y + 41, 294, 28, QColor(colors["highlight"]))
            painter.setPen(QColor(colors["selected"]))
            painter.drawText(x + 46, y + 60, self.title)
            painter.drawPixmap(QRect(x + 22, y + 47, 16, 16), self.icon)
            painter.setPen(QColor(colors["ink"]))
            painter.drawText(x + 46, y + 94, "Pixora")
            painter.drawPixmap(QRect(x + 22, y + 81, 16, 16), self.icon)
        painter.setClipping(False)
        painter.fillRect(split - 1, 0, 2, h, QColor("#ffda92"))
        painter.end()


class Personalize(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.en = parent.english
        self.base = parent.preset()
        self.original = current_accent()
        self.color = self.original
        self.incoming = None
        self.setWindowTitle(self.t("Personalisierung", "Personalization"))
        self.setStyleSheet("""
            QCheckBox::indicator:unchecked { border:1px solid #968ca2; background:#393346; border-radius:3px }
            QTimeEdit:disabled, QComboBox:disabled { background:#2d2936; color:#968ca2; border:1px solid #51485b }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        def line(*widgets):
            group = QHBoxLayout()
            for item in widgets:
                if item is None:
                    group.addStretch()
                else:
                    group.addWidget(item)
            layout.addLayout(group)
            return group

        def button(text, slot):
            widget = QPushButton(text)
            widget.setAutoDefault(False)
            widget.clicked.connect(slot)
            return widget

        title = QLabel(self.windowTitle())
        title.setObjectName("title")
        line(title, None, button(self.t("Importieren …", "Import…"), self.import_file),
             button(self.t("Exportieren …", "Export…"), self.export_file))
        self.info = QLabel()
        self.info.setObjectName("status")
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.PlainText)
        self.info.hide()
        layout.addWidget(self.info)
        self.include_icons = QCheckBox()
        self.include_icons.hide()
        layout.addWidget(self.include_icons)
        self.compare = Comparison(self.base, self.original, self.en)
        layout.addWidget(self.compare, 1)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(50)
        self.slider.setAccessibleName(self.t("Vorher und nachher vergleichen", "Compare before and after"))
        self.slider.valueChanged.connect(self.slide)
        line(QLabel(self.t("Vorher", "Before")), self.slider, QLabel(self.t("Nachher", "After")))
        self.profile = QComboBox()
        self.profile.addItem(self.t("Aktuelle Auswahl", "Current selection"), "")
        for key in data.PROFILES:
            self.profile.addItem("Dusk " + key, key)
        self.profile.setAccessibleName(self.t("Profil", "Profile"))
        self.description = QLabel()
        self.description.setObjectName("note")
        line(self.profile, self.description, None)
        self.pick = button("", self.choose)
        self.pick.setAccessibleName(self.t("Eigene Akzentfarbe", "Custom accent"))
        swatches = []
        for color in ("#8fd3ff", "#30e1b9", "#fbb954", "#f68181", "#a884f3"):
            swatch = button("", lambda checked=False, c=color: self.set_color(c))
            swatch.setFixedSize(28, 28)
            swatch.setAccessibleName(color)
            swatch.setToolTip(color)
            swatch.setStyleSheet(f"background:{color}; padding:0; border-radius:14px")
            swatches.append(swatch)
        line(QLabel(self.t("KDE-Akzent", "KDE accent")), *swatches, self.pick,
             button(self.t("Schemafarbe", "Use scheme"), lambda: self.set_color("")), None)
        self.automatic = QCheckBox(self.t("Automatischer Wechsel bei Anmeldung und nach Ortszeit",
                                          "Switch automatically at sign-in and by local time"))
        layout.addWidget(self.automatic)
        self.day, self.night = QTimeEdit(), QTimeEdit()
        for clock, title in ((self.day, self.t("Hell ab", "Light from")), (self.night, self.t("Dunkel ab", "Dark from"))):
            clock.setDisplayFormat("HH:mm")
            clock.setAccessibleName(title)
            clock.setMinimumHeight(30)
            clock.timeChanged.connect(self.redraw)
        self.palette_box = QComboBox()
        self.palette_box.setAccessibleName(self.t("Dunkles Farbschema", "Dark color scheme"))
        self.palette_box.addItems(actions.OPTIONS["palette"])
        self.palette_box.currentIndexChanged.connect(self.redraw)
        line(QLabel("Breeze Light"), self.day, None, QLabel(self.t("Dunkel", "Dark")), self.night, self.palette_box)
        self.dolphin = QCheckBox(self.t("Pixora-Ordnerfarben im Kontextmenü von Dolphin",
                                         "Pixora folder colors in the Dolphin context menu"))
        layout.addWidget(self.dolphin)
        self.profile.currentIndexChanged.connect(self.select_profile)
        self.automatic.toggled.connect(self.select_profile)
        undo = button(self.t("Akzent zurücksetzen …", "Restore accent…"), self.restore)
        undo.setEnabled(not parent.preview and "accent_color" in theme.history())
        self.confirm = button(self.t("Änderungen prüfen …", "Review changes…"), self.review)
        self.confirm.setObjectName("apply")
        self.confirm.setEnabled(not parent.preview)
        line(undo, None, button(self.t("Abbrechen", "Cancel"), self.reject), self.confirm)
        self.load(data.preferences(), self.original)
        self.resize(665, 595)

    def t(self, de, en):
        return en if self.en else de

    def load(self, prefs, color):
        self.profile.setCurrentIndex(0)
        self.automatic.setChecked(prefs["automatic"])
        self.dolphin.setChecked(prefs["dolphin"])
        for key, clock in (("day", self.day), ("night", self.night)):
            clock.setTime(QTime.fromString(prefs["schedule"][key], "HH:mm"))
        self.palette_box.setCurrentText(prefs["schedule"]["palette"])
        self.set_color(color)

    def selection(self):
        profile = self.profile.currentData()
        result = data.preset(self.incoming["preset"] if self.incoming else self.base, profile)
        if profile and not result["screens"] and not self.incoming and 0 not in self.parent().drafts:
            result["screens"] = list(self.parent().screen_numbers.values())
        return result

    def select_profile(self):
        if self.profile.currentData() and self.automatic.isChecked():
            self.palette_box.setCurrentText(self.selection()["palette"])
        self.redraw()

    def preferences(self):
        return dict(schedule=dict(day=self.day.time().toString("HH:mm"), night=self.night.time().toString("HH:mm"),
                                  palette=self.palette_box.currentText()),
                    automatic=self.automatic.isChecked(), dolphin=self.dolphin.isChecked())

    def slide(self, pos):
        self.compare.position = pos
        self.compare.update()

    def redraw(self):
        selection = self.selection()
        prefs = self.preferences()
        for control in (self.day, self.night, self.palette_box):
            control.setEnabled(prefs["automatic"])
        if prefs["automatic"]:
            selection["palette"] = data.palette_at(prefs["schedule"])
        switcher = describe("switcher", selection["switcher"], self.en)
        phase = describe("", dict(selection, plugin=theme.CYCLE), self.en).split(" · ")[0]
        self.description.setText(f'{selection["palette"]}  ·  Alt + Tab {switcher}  ·  {phase}')
        self.compare.after = self.compare.sample(selection, self.color)
        self.compare.update()

    def set_color(self, color):
        self.color = color
        self.pick.setText(color.upper() if color else self.t("Eigene …", "Custom…"))
        self.redraw()

    def choose(self):
        initial = self.color
        picker = QColorDialog(QColor(initial or self.compare.after[1]["focus"]), self)
        picker.currentColorChanged.connect(lambda color: self.set_color(color.name()))
        self.set_color(picker.selectedColor().name() if picker.exec() else initial)

    def restore(self):
        self.reject()
        self.parent().review("restore", keys=["accent_color"])

    def update_prefs(self):
        settings = self.parent().settings
        return dict(channel=settings.value("updates/channel", "stable"),
                    automatic=settings.value("updates/automatic", False, type=bool))

    def portable(self):
        values = self.incoming
        if not values:
            manager = self.parent()
            settings = manager.folders.settings
            groups = getattr(manager, "suggested_components", None)
            if groups is None:
                groups = theme.packages().selection()
            values = dict(version="pixora-1", language=manager.language.currentData(),
                          favorites={key: settings.value(key) for key in settings.childKeys()},
                          folders=manager.folders.selection(), components=groups, icons=browser.assignments(),
                          updates=self.update_prefs())
        result = dict(values, preset=self.selection(), accent=self.color, **self.preferences())
        return data.validate_portable(json.loads(json.dumps(result)))

    def error(self, exc):
        message = self.parent().translate(str(exc))
        if str(exc) == data.INVALID:
            message = self.t("Ungültige Pixora-Konfiguration.", "Invalid Pixora configuration.")
        if str(exc) == data.INVALID_SCHEDULE:
            message = self.t("Für Hell und Dunkel zwei verschiedene Uhrzeiten wählen.",
                             "Choose different times for light and dark mode.")
        warning = QMessageBox(QMessageBox.Warning, "Pixora", "", QMessageBox.Ok, self)
        warning.setTextFormat(Qt.PlainText)
        warning.setText(message)
        warning.exec()

    def export_file(self):
        path, _ = QFileDialog.getSaveFileName(self, self.windowTitle(), "Pixora-settings.json", "JSON (*.json)")
        if not path:
            return
        try:
            blob = json.dumps(self.portable(), indent=2).encode()
            if len(blob) > data.LIMIT or Path(path).is_symlink():
                raise ValueError(path)
            data.store(Path(path), blob)
            self.info.setText(self.t("Konfiguration gespeichert.", "Configuration saved."))
            self.info.show()
        except ERRORS as exc:
            self.error(exc)

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.windowTitle(), "", "JSON (*.json)")
        if not path:
            return
        try:
            values = data.load_portable(Path(path))
            if not set(values["preset"]["screens"]).issubset(self.parent().screen_numbers.values()):
                raise ValueError("Bildschirm nicht mehr verfügbar.")
            self.incoming = values
            self.load(values, values["accent"])
            self.include_icons.setText(self.t("Symbole für Anwendungen übernehmen",
                                               "Import application icons") + f' ({len(values["icons"])})')
            self.include_icons.setVisible(bool(values["icons"]))
            self.include_icons.setChecked(bool(values["icons"]))
            self.info.setText(self.t("Import zur Prüfung vorgemerkt", "Import ready for review") + " · " + Path(path).name)
            self.info.show()
        except ERRORS as exc:
            self.error(exc)

    def import_review(self, tree, changes):
        manager = self.parent()
        values = self.incoming
        for key, value in self.selection().items():
            if self.base[key] != value:
                row(tree, "Manager · " + name(key, self.en), str(self.base[key]), str(value))
        row(tree, self.t("Sprache", "Language"), manager.language.currentData(), values["language"])
        selection = manager.folders.selection()
        style, pair, drives, linked = values["folders"]
        row(tree, self.t("Ordnerauswahl", "Folder selection"), folder_colors.describe(selection, self.en),
            folder_colors.describe((style, tuple(pair), drives, linked), self.en))
        if values["components"] is not None:
            row(tree, self.t("Setup-Vorauswahl", "Setup selection"), "—", ", ".join(values["components"]) or "∅")
        for key, pair in values["favorites"].items():
            existing = manager.folders.settings.value(key)
            if existing is None:
                row(tree, key, "—", " + ".join(pair))
            elif existing != pair:
                row(tree, key, " + ".join(existing), self.t("Beibehalten", "Keep current"))
        for key, old in self.update_prefs().items():
            description = self.t("Kanal", "Channel") if key == "channel" else self.t("Automatisch", "Automatic")
            row(tree, "Updates · " + description, str(old), str(values["updates"][key]))
        for change in changes:
            entry = row(tree, change.name, change.before, change.key)
            entry.setToolTip(0, f"{change.id}\n{change.path}")
            entry.setToolTip(2, change.after)

    def import_settings(self):
        manager = self.parent()
        values = self.incoming
        if values["components"] is not None:
            manager.suggested_components = tuple(values["components"])
        for key, pair in values["favorites"].items():
            panel = manager.folders
            if not panel.settings.contains(key):
                panel.settings.setValue(key, pair)
                panel.presets.addItem(key, tuple(pair))
        style, pair, drives, linked = values["folders"]
        manager.folders.load((style, tuple(pair), drives, linked))
        manager.drafts.add(manager.forms.indexOf(manager.folders.style.parentWidget()))
        manager.language.setCurrentIndex(manager.language.findData(values["language"]))
        for key, value in values["updates"].items():
            manager.settings.setValue("updates/" + key, value)
        for settings in (manager.settings, manager.folders.settings):
            settings.sync()
            if settings.status() != QSettings.NoError:
                raise OSError(settings.fileName())

    def review(self):
        manager = self.parent()
        if manager.preview:
            return
        try:
            profile = bool(self.profile.currentData())
            accent = self.color if self.color != self.original else None
            plan = data.build(self.selection(), profile, accent, self.preferences())
            dialog = Review(manager, plan.profile)
            for key, (old, new) in plan.settings.items():
                row(dialog.tree, name(key, self.en), describe(key, old, self.en), describe(key, new, self.en))
            for change in plan.files:
                if change.path.suffix == ".json":
                    row(dialog.tree, self.t("Zeitplan", "Schedule"), schedule_summary(change.before),
                        schedule_summary(change.after))
                else:
                    status = self.t("Aus", "Off"), self.t("An", "On")
                    title = "KDE · Autostart" if change.path.parent.name == "autostart" else self.t(
                        "Dolphin · Ordnerfarben", "Dolphin · Folder colors")
                    entry = row(dialog.tree, title, status[bool(change.before)], status[bool(change.after)])
                    entry.setToolTip(0, str(change.path))
            if self.incoming:
                overrides = self.incoming["icons"] if self.include_icons.isChecked() else {}
                changes = browser.plan_assignments(overrides)
                self.import_review(dialog.tree, changes)
            if not plan.profile.errors and (plan.settings or plan.files or self.incoming):
                dialog.confirm.setEnabled(True)
                dialog.note.setText(self.t("Manager- und Setup-Auswahl werden nur geladen. Keine Paketinstallation.",
                                           "Manager and setup selections are loaded only. No packages will be installed.")
                                    if self.incoming else self.t("Abbrechen verwirft die Änderungen.",
                                                                  "Cancel to discard changes."))
            if not dialog.exec():
                return
            if self.incoming and self.incoming["updates"]["automatic"] and not self.update_prefs()["automatic"]:
                message = self.t("Automatische Online-Prüfung auf Updates aktivieren?",
                                 "Enable automatic online update checks?")
                if QMessageBox.question(self, "Pixora", message, QMessageBox.Yes | QMessageBox.No,
                                        QMessageBox.No) != QMessageBox.Yes:
                    return
            if self.incoming and changes != browser.plan_assignments(overrides):
                raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
            data.execute(plan, profile, accent)
            if self.incoming:
                browser.apply_assignments(changes)
                if changes and not browser.refresh_cache():
                    QMessageBox.information(self, "Pixora", self.t("Symbole sind nach der nächsten Anmeldung sichtbar.",
                                                                    "Icons will appear at the next sign-in."))
                self.import_settings()
            if self.incoming or profile:
                manager.load_preset(plan.profile.preset)
            else:
                manager.select(manager.forms.currentIndex())
            if not self.incoming:
                manager.show_status("Auswahl übernommen.")
            self.accept()
        except ERRORS as exc:
            self.error(exc)
