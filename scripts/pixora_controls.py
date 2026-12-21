"""Interactive, isolated Qt Widgets sample for the application style page."""
import os
from pathlib import Path
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFrame, QGraphicsScene, QGraphicsView, QGridLayout,
    QLabel, QLineEdit, QPushButton, QSlider, QStyleFactory, QWidget,
)

import pixora_kvantum


def create_style(style, accent):
    if style != "kvantum":
        return QStyleFactory.create(style)
    # Kvantum reads the selection synchronously in its constructor. Keep the
    # temporary config private to that call and never process events here.
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "Kvantum"
        pixora_kvantum.write(folder / accent, accent)
        (folder / "kvantum.kvconfig").write_text(f"[General]\ntheme={accent}\n")
        old = os.environ.get("XDG_CONFIG_HOME")
        try:
            os.environ["XDG_CONFIG_HOME"] = tmp
            return QStyleFactory.create("kvantum")
        finally:
            if old is None:
                del os.environ["XDG_CONFIG_HOME"]
            else:
                os.environ["XDG_CONFIG_HOME"] = old


class Controls(QGraphicsView):
    """Keep the manager's own style sheet out of the preview controls."""

    def __init__(self):
        super().__init__()
        self.setFrameShape(QFrame.NoFrame)
        self.setScene(QGraphicsScene(self))
        self.panel = QWidget()
        self.panel.setFixedSize(550, 226)
        self.panel.setAutoFillBackground(True)
        grid = QGridLayout(self.panel)
        grid.setContentsMargins(26, 18, 26, 18)
        grid.setHorizontalSpacing(20)
        grid.setVerticalSpacing(12)
        self.title = QLabel("Name")
        self.format_label = QLabel("Format")
        self.size_label = QLabel()
        self.filename = QLineEdit()
        self.formats = QComboBox()
        self.formats.addItems(["PNG", "SVG", "WebP"])
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(10, 200)
        self.percent = QLabel()
        self.slider.valueChanged.connect(lambda value: self.percent.setText(f"{value} %"))
        self.transparent = QCheckBox()
        self.reset = QPushButton()
        self.reset.clicked.connect(self.defaults)
        self.defaults()
        grid.addWidget(self.title, 0, 0)
        grid.addWidget(self.filename, 0, 1)
        grid.addWidget(self.format_label, 0, 2)
        grid.addWidget(self.formats, 0, 3)
        grid.addWidget(self.size_label, 1, 0)
        grid.addWidget(self.slider, 1, 1, 1, 2)
        grid.addWidget(self.percent, 1, 3)
        grid.addWidget(self.transparent, 2, 0, 1, 2)
        grid.addWidget(self.reset, 2, 2, 1, 2)
        grid.setColumnStretch(1, 1)
        self.scene().addWidget(self.panel)
        self.styles = {}

    def defaults(self):
        self.filename.setText("Pixora")
        self.formats.setCurrentIndex(0)
        self.slider.setValue(100)
        self.transparent.setChecked(True)

    def display(self, style, accent, english):
        self.size_label.setText(("Größe", "Size")[english])
        self.transparent.setText(("Transparenter Hintergrund", "Transparent background")[english])
        self.reset.setText(("Zurücksetzen", "Reset")[english])
        # A null style inherits the current application style and palette.
        key = (style, accent if style == "kvantum" else None)
        if key not in self.styles:
            sample = create_style(style, accent) if style != "keep" else None
            if sample:
                sample.setParent(self)
            self.styles[key] = sample
        sample = self.styles[key]
        for widget in [self.panel, *self.panel.findChildren(QWidget)]:
            widget.setStyle(sample)
        if sample:
            palette = sample.standardPalette()
            sample.polish(palette)
            self.panel.setPalette(palette)
        else:
            self.panel.setPalette(QApplication.palette())
        return sample is not None
