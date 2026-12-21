"""Shared progress display for reviewed, non-interruptible file transactions."""
from contextlib import contextmanager

from PySide6.QtCore import QEventLoop, Qt
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QProgressBar, QVBoxLayout

from pixora_review import name


class Progress(QDialog):
    def reject(self):
        # The file transaction owns rollback once the user confirms the plan.
        pass


@contextmanager
def progress(parent):
    en = parent.english
    window = Progress(parent)
    window.setWindowTitle("Pixora Dusk")
    window.setWindowModality(Qt.WindowModal)
    window.setWindowFlag(Qt.WindowCloseButtonHint, False)
    layout = QVBoxLayout(window)
    label = QLabel()
    label.setTextFormat(Qt.PlainText)
    label.setMinimumWidth(410)
    label.setMaximumWidth(540)
    label.setWordWrap(True)
    bar = QProgressBar()
    bar.setRange(0, 0)
    layout.addWidget(label)
    layout.addWidget(bar)

    def report(done, total, action, asset):
        caption = {"prepare": ("Vorbereiten", "Preparing"), "backup": ("Sichern", "Backing up"),
                   "check": ("Prüfen", "Checking")}.get(action)
        label.setText((caption[en] if caption else name(action, en)) + " · " + asset)
        bar.setMaximum(total)
        bar.setValue(done)
        QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)

    window.show()
    try:
        report(0, 0, "check", "Pixora Dusk")
        yield report
    finally:
        window.done(0)
        window.deleteLater()
