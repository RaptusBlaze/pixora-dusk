"""Folder color controls and a preview rendered from the installation SVGs."""
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QInputDialog, QLabel,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)

import folder_colors as folders
import pixora_theme as theme


class FolderPanel:
    def __init__(self, form, view, manager):
        self.manager = manager
        self.translate = manager.translate
        self.settings = QSettings(str(theme.STATE / "folders.ini"), QSettings.IniFormat)
        self.style = QComboBox()
        for key, title in folders.STYLES.items():
            self.style.addItem(title, key)
        self.style.setCurrentIndex(self.style.findData("dusk"))
        self.original = QCheckBox("Originalfarben")
        shape = QHBoxLayout()
        shape.setSpacing(12)
        shape.addWidget(self.style, 1)
        shape.addWidget(self.original)
        form.addRow(manager.caption("Ordnerform"), shape)
        self.drives = QComboBox()
        for key, title in folders.STYLES.items():
            self.drives.addItem(title, key)
        self.drives.setCurrentIndex(self.drives.findData("dusk"))
        self.linked = QCheckBox("Ordnerfarben übernehmen")
        drive_row = QHBoxLayout()
        drive_row.setSpacing(12)
        drive_row.addWidget(self.drives, 1)
        drive_row.addWidget(self.linked)
        form.addRow(manager.caption("Laufwerke"), drive_row)
        self.presets = QComboBox()
        self.presets.addItem("Eigene Kombination")
        self.presets.setPlaceholderText("Originalfarben")
        for name, pair in folders.PRESETS.items():
            self.presets.addItem(name, pair)
        for name in self.settings.childKeys():
            pair = self.settings.value(name)
            if isinstance(pair, list) and len(pair) == 2 and all(c in folders.COLORS for c in pair):
                self.presets.addItem(name, tuple(pair))
        row = QHBoxLayout()
        row.addWidget(self.presets, 1)
        self.save_button = QPushButton()
        self.save_button.clicked.connect(self.save)
        row.addWidget(self.save_button)
        form.addRow(manager.caption("Vorlage"), row)
        color_row = QHBoxLayout()
        color_row.setSpacing(10)
        self.fields = []
        for title in ("Ordnerfarbe", "Symbolfarbe"):
            field = QComboBox()
            for color, name in folders.COLORS.items():
                swatch = QPixmap(16, 16)
                swatch.fill(self.accent() if color == folders.ACCENT else QColor(color))
                field.addItem(QIcon(swatch), name, color)
            self.fields.append(field)
            field.setAccessibleName(title)
            if len(self.fields) > 1:
                color_row.addWidget(manager.caption(title))
            color_row.addWidget(field, 1)
        form.addRow(manager.caption("Ordnerfarbe"), color_row)
        self.preview = QWidget()
        view.addWidget(self.preview)
        layout = QVBoxLayout(self.preview)
        self.samples = []
        for background in ("#252431", "#f5f2ea"):
            strip = QWidget()
            strip.setStyleSheet(f"background:{background}")
            layout.addWidget(strip)
            line = QHBoxLayout(strip)
            for name in ("folder", "folder-music", "folder-download", "folder-pictures",
                         "drive-harddisk", "drive-harddisk-root", "drive-removable-media"):
                column = QVBoxLayout()
                line.addLayout(column)
                for size in (64, 16):
                    sample = QLabel()
                    sample.setAlignment(Qt.AlignCenter)
                    column.addWidget(sample)
                    self.samples.append((name, size, sample))
        self.style.currentIndexChanged.connect(self.refresh)
        self.drives.currentIndexChanged.connect(self.refresh)
        self.linked.toggled.connect(self.refresh)
        self.original.toggled.connect(self.linked.setDisabled)
        self.original.toggled.connect(self.refresh)
        self.presets.activated.connect(self.choose)
        for field in self.fields:
            field.currentIndexChanged.connect(self.refresh)
        self.presets.setCurrentIndex(1)
        self.set_colors(self.presets.currentData())

    def retranslate(self):
        tr = self.translate
        self.original.setText(tr("Originalfarben"))
        self.linked.setText(tr("Ordnerfarben übernehmen"))
        self.save_button.setText(tr("Speichern …"))
        self.presets.setPlaceholderText(tr("Originalfarben"))
        self.presets.setItemText(0, tr("Eigene Kombination"))
        for index, name in enumerate(folders.PRESETS, 1):
            self.presets.setItemText(index, tr(name))
        for field, title in zip(self.fields, ("Ordnerfarbe", "Symbolfarbe")):
            field.setAccessibleName(tr(title))
            for index, name in enumerate(folders.COLORS.values()):
                field.setItemText(index, tr(name))

    def selection(self):
        return self.style.currentData(), self.colors(), self.drives.currentData(), self.linked.isChecked()

    def load(self, choice):
        style, pair, drives, linked = choice
        self.drives.setCurrentIndex(self.drives.findData(drives))
        self.linked.setChecked(linked)
        self.style.setCurrentIndex(self.style.findData(style))
        self.set_colors(pair)

    def accent(self):
        return self.presets.palette().color(QPalette.ColorRole.Highlight)

    def colors(self):
        if self.original.isChecked():
            return folders.ORIGINAL
        return tuple(field.currentData() for field in self.fields)

    def choose(self, index):
        pair = self.presets.itemData(index)
        if pair:
            self.set_colors(pair)
        else:
            self.refresh()

    def set_colors(self, pair):
        self.original.setChecked(pair == folders.ORIGINAL)
        if pair == folders.ORIGINAL:
            self.refresh()
            return
        for field, value in zip(self.fields, pair):
            field.blockSignals(True)
            field.setCurrentIndex(field.findData(value))
            field.blockSignals(False)
        self.refresh()

    def refresh(self):
        self.save_button.setDisabled(self.manager.preview or self.original.isChecked())
        for control in [self.presets, *self.fields]:
            control.setDisabled(self.original.isChecked())
        if self.preview.isHidden():
            return
        colors = self.colors()
        selected = next((i for i in range(1, self.presets.count())
                         if self.presets.itemData(i) == colors), 0)
        self.presets.setCurrentIndex(-1 if colors == folders.ORIGINAL else selected)
        rendered = {}
        for name, size, sample in self.samples:
            if name not in rendered:
                if name.startswith("drive-"):
                    pair = colors if self.linked.isChecked() else folders.ORIGINAL
                    svg = folders.render_drive(name + ".svg", self.drives.currentData(), pair)
                else:
                    path = folders.SOURCE / "scalable/places" / (name + ".svg")
                    svg = folders.render(path, *colors, self.style.currentData())
                svg = svg.replace(b"fill:currentColor", b"fill:" + self.accent().name().encode())
                rendered[name] = QSvgRenderer(svg)
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)
            with QPainter(pixmap) as painter:
                rendered[name].render(painter)
            sample.setPixmap(pixmap)

    def save(self):
        if self.manager.preview:
            return
        name, ok = QInputDialog.getText(self.preview, self.translate("Vorlage speichern"), self.translate("Name"))
        name = name.strip()
        if not ok:
            return
        if (not name or not name.isprintable() or "/" in name or "\\" in name
                or name in folders.PRESETS or self.presets.findText(name) >= 0):
            QMessageBox.warning(self.preview, "Pixora", self.translate("Bitte einen neuen Namen ohne Schrägstrich wählen."))
            return
        self.settings.setValue(name, list(self.colors()))
        self.settings.sync()
        if self.settings.status() != QSettings.NoError:
            QMessageBox.warning(self.preview, "Pixora", self.translate("Vorlage konnte nicht gespeichert werden."))
            return
        self.presets.addItem(name, self.colors())
        self.presets.setCurrentIndex(self.presets.count() - 1)
