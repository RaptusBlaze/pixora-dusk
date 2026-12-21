"""Color controls and portable settings for the Pixora Theme Manager."""
import json
from pathlib import Path
import subprocess

from PySide6.QtCore import QSettings, Qt, QTime
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDialog, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QMessageBox, QPushButton, QSlider, QTimeEdit,
                               QVBoxLayout, QWidget)

import folder_colors
import pixora_actions as actions
import pixora_browser_data as browser
from pixora_maintenance import TITLES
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


def preview_colors(palette, accent):
    colors = pixora_preview.scheme(palette)
    if accent:
        colors.update(highlight=accent, focus=accent,
                      selected="#211e29" if QColor(accent).lightness() > 130 else "#ffffff")
    return colors


def schemes():
    combo = QComboBox()
    for key in actions.OPTIONS["palette"]:
        icon = QIcon()
        try:
            swatch = QPixmap(16, 16)
            swatch.fill(QColor(pixora_preview.scheme(key)["focus"]))
            icon = QIcon(swatch)
        except (OSError, KeyError, ValueError):
            pass  # The distribution may not ship Breeze Dark.
        combo.addItem(icon, describe("palette", key, False), key)
    return combo


def review_changes(manager, **choices):
    if manager.preview:
        return False
    plan = data.build(**choices)
    if not Review(manager, plan).exec():
        return False
    data.execute(plan, **choices)
    return True


class ColorPanel:
    """Keep KDE color edits separate from wallpaper, app styles and the switcher."""
    def __init__(self, manager, form):
        self.manager = manager
        self.scheme = schemes()
        self.original = self.color = ""
        self.active = None
        scheme_label = manager.caption("Farbschema")
        scheme_label.setBuddy(self.scheme)
        form.addRow(scheme_label, self.scheme)
        self.defaults = QPushButton()
        self.defaults.setObjectName("scheme")
        self.defaults.setCheckable(True)
        self.defaults.clicked.connect(lambda: self.set_color(""))
        self.pick = QPushButton()
        self.pick.clicked.connect(self.choose)
        self.swatches = {}
        line = QHBoxLayout()
        line.setSpacing(8)
        line.addWidget(self.defaults)
        for color in ("#8fd3ff", "#30e1b9", "#fbb954", "#f68181", "#a884f3"):
            swatch = QPushButton()
            swatch.setCheckable(True)
            swatch.setFixedSize(30, 30)
            swatch.setAccessibleName(color)
            swatch.setToolTip(color)
            swatch.setStyleSheet(f"""
                QPushButton {{background:{color}; color:#211e29; font-weight:bold; padding:0;
                              border:2px solid #211e29; border-radius:15px}}
                QPushButton:checked, QPushButton:hover, QPushButton:focus {{border-color:#fff1cd}}
            """)
            swatch.clicked.connect(lambda checked=False, c=color: self.set_color(c))
            line.addWidget(swatch)
            self.swatches[color] = swatch
        line.addWidget(self.pick)
        line.addStretch()
        form.addRow(manager.caption("KDE-Akzent"), line)
        self.comparison = QWidget()
        line = QHBoxLayout(self.comparison)
        line.setContentsMargins(0, 0, 0, 0)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(50)
        self.slider.valueChanged.connect(self.slide)
        self.before = QLabel()
        line.addWidget(self.before)
        line.addWidget(self.slider)
        line.addWidget(manager.caption("Nachher"))
        form.insertRow(0, self.comparison)

    def retranslate(self):
        tr = self.manager.translate
        self.slider.setAccessibleName(tr("Vorher und nachher vergleichen"))
        self.defaults.setText(tr("Schemafarbe"))
        self.pick.setAccessibleName(tr("Eigene Akzentfarbe"))
        self.update_buttons()

    def update_buttons(self):
        self.defaults.setChecked(not self.color)
        for color, button in self.swatches.items():
            button.setChecked(color == self.color)
            button.setText("✓" if button.isChecked() else "")
        custom = self.color and self.color not in self.swatches
        self.pick.setText(self.color.upper() if custom else self.manager.translate("Eigene …"))

    def set_color(self, color):
        self.color = color
        self.update_buttons()
        self.redraw()

    def choose(self):
        initial = self.color
        try:
            colors = preview_colors(self.scheme.currentData(), initial)
        except (OSError, KeyError, ValueError):
            colors = preview_colors("PixoraDusk", initial)
        picker = QColorDialog(QColor(colors["focus"]), self.manager)
        picker.currentColorChanged.connect(lambda color: self.set_color(color.name()))
        self.set_color(picker.selectedColor().name() if picker.exec() else initial)

    def load(self, active):
        old = self.original
        self.original = current_accent()
        self.active = active
        if self.color == old:
            self.color = self.original
        self.update_buttons()
        self.redraw()

    def slide(self, pos):
        item = self.manager.scene.rootObject()
        if item and item.property("page") == 2:
            item.setProperty("comparePosition", pos / 100)

    def redraw(self):
        item = self.manager.scene.rootObject()
        if not item or item.property("page") != 2:
            return
        self.manager.update_actions()
        selected = self.scheme.currentData()
        after = preview_colors(selected, self.color)
        before = None
        if self.active in (*actions.OPTIONS["palette"], "BreezeLight"):
            try:
                before = preview_colors(self.active, self.original)
            except (OSError, KeyError, ValueError):
                pass
        self.before.setText(self.manager.translate("Vorher") if before else "Pixora Dusk")
        if not before:
            before = preview_colors("PixoraDusk", self.original)
        compare = before != after
        self.comparison.setVisible(compare)
        item.setProperty("beforePalette", before or after)
        item.setProperty("paletteData", after)
        item.setProperty("comparePosition", self.slider.value() / 100 if compare else 0)

    def apply(self, page):
        choices = {}
        if (page in self.manager.drafts or self.color == self.original or
                self.active in actions.OPTIONS["palette"] and self.active != self.scheme.currentData()):
            choices["palette"] = self.scheme.currentData()
        if self.color != self.original:
            choices["accent"] = self.color
        if review_changes(self.manager, **choices):
            self.manager.drafts.discard(page)
            self.manager.select(page)
            self.manager.show_status("Auswahl übernommen.")


class Schedule(QDialog):
    def __init__(self, manager):
        super().__init__(manager)
        tr = manager.translate
        self.setWindowTitle(tr("Zeitplan"))
        self.saved = data.preferences()
        schedule = self.saved["schedule"]
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)
        self.automatic = QCheckBox(tr("Automatisch zwischen Hell und Dunkel wechseln"))
        layout.addWidget(self.automatic)
        form = QFormLayout()
        self.day, self.night = QTimeEdit(), QTimeEdit()
        for clock, key, label in ((self.day, "day", "Hell ab"), (self.night, "night", "Dunkel ab")):
            clock.setDisplayFormat("HH:mm")
            clock.setTime(QTime.fromString(schedule[key], "HH:mm"))
            clock.setAccessibleName(tr(label))
            clock.setMinimumHeight(34)
            clock.timeChanged.connect(self.update_controls)
            form.addRow(tr(label), clock)
        self.scheme = schemes()
        self.scheme.setCurrentIndex(self.scheme.findData(schedule["palette"]))
        self.scheme.currentIndexChanged.connect(self.update_controls)
        form.addRow(tr("Dunkles Farbschema"), self.scheme)
        layout.addLayout(form)
        self.note = QLabel()
        self.note.setObjectName("note")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton(tr("Abbrechen"))
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.confirm = QPushButton(tr("Änderungen prüfen …"))
        self.confirm.setObjectName("apply")
        self.confirm.clicked.connect(self.review)
        buttons.addWidget(self.confirm)
        layout.addLayout(buttons)
        self.automatic.toggled.connect(self.update_controls)
        self.automatic.setChecked(self.saved["automatic"])
        self.update_controls()
        self.setMinimumWidth(440)

    def schedule(self):
        return dict(day=self.day.time().toString("HH:mm"), night=self.night.time().toString("HH:mm"),
                    palette=self.scheme.currentData())

    def update_controls(self):
        enabled = self.automatic.isChecked()
        for field in (self.day, self.night, self.scheme):
            field.setEnabled(enabled)
        valid = not enabled or self.day.time() != self.night.time()
        changed = enabled != self.saved["automatic"] or (enabled and self.schedule() != self.saved["schedule"])
        self.confirm.setEnabled(valid and changed and not self.parent().preview)
        if not valid:
            note = "Für Hell und Dunkel zwei verschiedene Uhrzeiten wählen."
        elif enabled:
            note = "Tagsüber gilt Breeze Light. Der Wechsel startet bei der Anmeldung und folgt der Ortszeit."
        else:
            note = "Ohne Zeitplan bleibt das aktuelle Farbschema aktiv."
        self.note.setText(self.parent().translate(note))

    def review(self):
        manager = self.parent()
        try:
            enabled = self.automatic.isChecked()
            schedule = self.schedule() if enabled else self.saved["schedule"]
            if review_changes(manager, automatic=enabled, schedule=schedule):
                manager.select(manager.forms.currentIndex())
                self.accept()
        except ERRORS as exc:
            QMessageBox.warning(self, "Pixora", manager.translate(str(exc)))


class Configuration:
    """One file picker for small desktop selections and full configurations."""
    def __init__(self, manager):
        self.manager = manager
        self.en = manager.english

    def t(self, de, en):
        return en if self.en else de

    def update_prefs(self):
        settings = self.manager.settings
        return dict(channel=settings.value("updates/channel", "stable"),
                    automatic=settings.value("updates/automatic", False, type=bool))

    def portable(self):
        manager = self.manager
        settings = manager.folders.settings
        groups = getattr(manager, "suggested_components", None)
        if groups is None:
            groups = theme.packages().selection()
        colors = manager.colors
        accent = colors.color if colors.active is not None else current_accent()
        values = dict(version="pixora-1", language=manager.language.currentData(),
                      favorites={key: settings.value(key) for key in settings.childKeys()},
                      folders=manager.folders.selection(), components=groups, icons=browser.assignments(),
                      updates=self.update_prefs(), preset=manager.preset(), accent=accent, **data.preferences())
        return data.validate_portable(json.loads(json.dumps(values)))

    def error(self, exc):
        message = self.manager.translate(str(exc))
        if str(exc) == data.INVALID:
            message = self.t("Ungültige Pixora-Konfiguration.", "Invalid Pixora configuration.")
        if str(exc) == data.INVALID_SCHEDULE:
            message = self.manager.translate("Für Hell und Dunkel zwei verschiedene Uhrzeiten wählen.")
        warning = QMessageBox(QMessageBox.Warning, "Pixora", "", QMessageBox.Ok, self.manager)
        warning.setTextFormat(Qt.PlainText)
        warning.setText(message)
        warning.exec()

    def export_file(self, basic=False):
        if self.manager.preview:
            return
        title = self.manager.translate("Nur Design exportieren …" if basic else "Konfiguration exportieren …")
        filename = "Pixora.json" if basic else "Pixora-settings.json"
        path, _ = QFileDialog.getSaveFileName(self.manager, title, filename, "JSON (*.json)")
        if not path:
            return
        try:
            values = actions.validate(self.manager.preset()) if basic else self.portable()
            blob = json.dumps(values, indent=2).encode()
            if len(blob) > data.LIMIT or Path(path).is_symlink():
                raise ValueError(path)
            data.store(Path(path), blob)
            self.manager.show_status("Konfiguration gespeichert.")
        except ERRORS as exc:
            self.error(exc)

    def import_file(self):
        manager = self.manager
        if manager.preview:
            return
        title = manager.translate("Konfiguration laden …")
        path, _ = QFileDialog.getOpenFileName(manager, title, "", "JSON (*.json)")
        if not path:
            return
        try:
            values = data.load_configuration(Path(path))
            if values["version"] != "pixora-1":
                manager.load_preset(values)
                return
            if not set(values["preset"]["screens"]).issubset(manager.screen_numbers.values()):
                raise ValueError("Bildschirm nicht mehr verfügbar.")
            self.incoming = values
            self.base = manager.preset()
            self.review()
        except ERRORS as exc:
            self.error(exc)

    def import_review(self, tree, changes):
        manager = self.manager
        values = self.incoming

        def display(key, value):
            if isinstance(value, bool):
                return self.t("An", "On") if value else self.t("Aus", "Off")
            if key == "screens":
                return ", ".join(str(n + 1) for n in value) or "—"
            if key == "mode":
                return manager.mode.itemText(value)
            if key in ("palette", "style", "splash", "switcher"):
                return describe(key, value, self.en)
            box = {"accent": manager.accent, "widget": manager.app_style, "variant": manager.variant,
                   "language": manager.language}.get(key)
            if box:
                return box.itemText(box.findData(value))
            return str(value)

        labels = {"mode": "Tageszeit", "screens": "Bildschirme", "animate": "Animationen", "panorama": "Panorama",
                  "accent": "Kvantum", "font": "Schrift", "size": "Punktgröße", "variant": "Kitty / Neovim"}
        for key, value in values["preset"].items():
            if self.base[key] != value:
                label = manager.translate(labels[key]) if key in labels else name(key, self.en)
                row(tree, "Manager · " + label, display(key, self.base[key]), display(key, value))
        if manager.language.currentData() != values["language"]:
            row(tree, self.t("Sprache", "Language"), manager.language.currentText(),
                display("language", values["language"]))
        selection = manager.folders.selection()
        style, pair, drives, linked = values["folders"]
        proposed = (style, tuple(pair), drives, linked)
        if selection != proposed:
            row(tree, self.t("Ordnerauswahl", "Folder selection"), folder_colors.describe(selection, self.en),
                folder_colors.describe(proposed, self.en))
        if values["components"] is not None:
            selected = ", ".join(TITLES[k][self.en] for k in values["components"]) or "∅"
            row(tree, self.t("Setup-Vorauswahl", "Setup selection"), "—", selected)
        for key, pair in values["favorites"].items():
            existing = manager.folders.settings.value(key)
            if existing is None:
                row(tree, key, "—", " + ".join(pair))
            elif existing != pair:
                row(tree, key, " + ".join(existing), self.t("Beibehalten", "Keep current"))
        for key, old in self.update_prefs().items():
            if old == values["updates"][key]:
                continue
            description = self.t("Kanal", "Channel") if key == "channel" else self.t("Automatisch", "Automatic")
            row(tree, "Updates · " + description, display(key, old), display(key, values["updates"][key]))
        for change in changes:
            entry = row(tree, change.name, change.before, change.key)
            entry.setToolTip(0, f"{change.id}\n{change.path}")
            entry.setToolTip(2, change.after)

    def import_settings(self):
        manager = self.manager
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
        manager, values = self.manager, self.incoming
        prefs = data.preferences()
        choices = {}
        if values["accent"] != current_accent():
            choices["accent"] = values["accent"]
        if values["dolphin"] != prefs["dolphin"]:
            choices["dolphin"] = values["dolphin"]
        if any(values[key] != prefs[key] for key in ("automatic", "schedule")):
            choices.update(automatic=values["automatic"], schedule=values["schedule"])
        plan = data.build(**choices)
        dialog = Review(manager, plan)
        dialog.setWindowTitle(self.t("Konfiguration prüfen", "Review configuration"))
        include = QCheckBox(self.t("Symbole für Anwendungen übernehmen", "Import application icons")
                            + f' ({len(values["icons"])})')
        include.setChecked(bool(values["icons"]))
        if values["icons"]:
            dialog.layout().insertWidget(1, include)
        changes = ()

        def refresh():
            nonlocal changes
            dialog.populate()
            try:
                changes = browser.plan_assignments(values["icons"] if include.isChecked() else {})
                self.import_review(dialog.tree, changes)
                if not plan.errors and dialog.tree.topLevelItemCount():
                    dialog.confirm.setEnabled(True)
                    dialog.note.setText(self.t("Design und Paketauswahl werden vorgemerkt. Alle anderen Änderungen "
                                               "gelten sofort.", "Design and package choices are staged. All other "
                                               "changes take effect immediately."))
            except ERRORS as exc:
                dialog.confirm.setEnabled(False)
                dialog.note.setText(manager.translate(str(exc)))

        include.toggled.connect(refresh)
        refresh()
        if not dialog.exec():
            return
        if values["updates"]["automatic"] and not self.update_prefs()["automatic"]:
            message = self.t("Automatische Online-Prüfung auf Updates aktivieren?",
                             "Enable automatic online update checks?")
            if QMessageBox.question(manager, "Pixora", message, QMessageBox.Yes | QMessageBox.No,
                                    QMessageBox.No) != QMessageBox.Yes:
                return
        if changes != browser.plan_assignments(values["icons"] if include.isChecked() else {}):
            raise RuntimeError("Die Auswahl hat sich geändert. Vorschau erneut öffnen.")
        data.execute(plan, **choices)
        browser.apply_assignments(changes)
        if changes and not browser.refresh_cache():
            QMessageBox.information(manager, "Pixora", self.t("Symbole sind nach der nächsten Anmeldung sichtbar.",
                                                            "Icons will appear at the next sign-in."))
        self.import_settings()
        manager.colors.set_color(values["accent"])
        manager.load_preset(values["preset"])
