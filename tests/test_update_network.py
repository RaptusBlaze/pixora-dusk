"""Exercise Qt download lifetimes and online selections without network connections."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


class DownloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
            import PySide6.QtQuickWidgets
        except ImportError:
            raise unittest.SkipTest("The optional manager requires PySide6 with QtQuickWidgets")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        env = patch.dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", HOME=tmp.name,
                         XDG_CONFIG_HOME=tmp.name, XDG_CACHE_HOME=tmp.name)
        env.start()
        cls.addClassCleanup(env.stop)
        cls.app = QApplication.instance() or QApplication([])
        scripts = Path(__file__).resolve().parents[1] / "scripts"
        with patch.object(sys, "path", [str(scripts), *sys.path]):
            import pixora_maintenance
        cls.maintenance = pixora_maintenance

    def setUp(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QDialog, QTreeWidget
        manager = self.manager = QDialog()
        manager.english = True
        manager.settings = QSettings(os.environ["XDG_CONFIG_HOME"] + "/updates.ini", QSettings.IniFormat)
        manager.inventory = QTreeWidget(manager)
        manager.available = None
        manager.groups = {key: ("current", [], [], []) for key in self.maintenance.COMPONENTS}
        manager.show()
        self.addCleanup(manager.close)

    def protected_selection(self):
        from pixora_packages import NVIM, save_json
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        theme = self.maintenance.theme
        for mock in (patch.dict(os.environ, HOME=tmp.name, XDG_CONFIG_HOME=tmp.name,
                                KITTY_CONFIG_DIRECTORY=tmp.name + "/kitty"),
                     patch.multiple(theme, DATA=root / "share", STATE=root / "state")):
            mock.start()
            self.addCleanup(mock.stop)
        packages = theme.packages()
        save_json(packages.choice, ("kitty", "nvim", "lazyvim"))
        conflict = packages.destination(NVIM)
        conflict.parent.mkdir(parents=True)
        conflict.symlink_to(root / "custom.lua")
        # LazyVim itself is valid. Its required Neovim theme is protected.
        config = root / "nvim/lua/config"
        config.mkdir(parents=True)
        (root / "nvim/init.lua").touch()
        (config / "lazy.lua").write_text('{"LazyVim/LazyVim", import = "plugins"}')
        manager = self.manager
        manager.preview = False
        manager.versions = {key: [] for key in manager.groups}
        manager.groups["nvim"] = ("blocked", [], [packages.inspect(NVIM)], [])
        manager.groups["lazyvim"] = manager.groups["kitty"] = ("absent", [], [], [])
        build = dict(version="0.4.0", revision="a" * 40, date="2026-12-22")
        manager.available = self.maintenance.updates.Release("stable", build, (), 7, "0" * 64)
        return packages

    def test_single_protected_component_or_dependency_cannot_download(self):
        from PySide6.QtCore import Qt
        self.protected_selection()
        ui = self.maintenance
        for key in ("nvim", "lazyvim"):
            with self.subTest(key=key), patch.object(ui, "fetch") as fetch:
                row = ui.row(self.manager.inventory, key)
                row.setData(0, Qt.UserRole, key)
                self.manager.inventory.setCurrentItem(row)
                dialog = ui.Updates(self.manager, download=True)
                self.assertEqual(dialog.target.currentData(), (key,))
                self.assertIn(ui.TITLES[key][1] + " · Protected", dialog.notes.toPlainText())
                self.assertFalse(dialog.download.isEnabled())
                dialog.download.click()
                fetch.assert_not_called()

    def test_batch_previews_only_remaining_files_when_a_dependency_is_protected(self):
        from PySide6.QtWidgets import QDialog
        packages = self.protected_selection()
        ui = self.maintenance
        source = packages.data.parent / "archive"
        for key in packages.selection():
            for name in ui.COMPONENTS[key]:
                path = source / "extras" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"new")
        dialog = ui.Updates(self.manager)
        self.assertEqual(dialog.target.currentData(), packages.selection())
        self.assertIn("Neovim · Will skip", dialog.notes.toPlainText())
        self.assertIn("LazyVim · Will skip", dialog.notes.toPlainText())
        self.assertTrue(dialog.download.isEnabled())
        previews = []

        def reject(preview):
            previews.append(preview)
            return QDialog.Rejected

        with patch.object(ui, "update_caption"), patch.object(ui, "fetch") as fetch, \
             patch.object(ui.updates, "unpack", return_value=source), \
             patch.object(ui.Review, "exec", reject), \
             patch.object(ui.QMessageBox, "warning") as warning:
            dialog.download.click()
            fetch.assert_called_once()
            fetch.call_args.args[3](b"archive", "")
            warning.assert_not_called()
        preview, = previews
        self.assertEqual(preview.heading.text(), "Kitty")
        self.assertEqual(set(preview.plan.skipped), {"nvim", "lazyvim"})
        self.assertEqual({i.name for i in preview.plan.files}, set(ui.COMPONENTS["kitty"]))
        self.assertTrue(preview.confirm.isEnabled())
        self.assertFalse(packages.kitty.exists())

    def test_only_saved_selection_uses_batch_review_even_for_one_component(self):
        from pixora_packages import save_json
        packages = self.protected_selection()
        save_json(packages.choice, ("kitty",))
        ui = self.maintenance
        dialog = ui.Updates(self.manager)
        with patch.object(ui, "update_caption"), patch.object(ui, "fetch") as fetch, \
             patch.object(ui.updates, "unpack"), patch.object(ui, "review_component", return_value=False) as review:
            for label, batch in (("Saved selection", True), ("Kitty", False)):
                dialog.target.setCurrentText(label)
                self.assertEqual(dialog.target.currentData(), ("kitty",))
                dialog.download.click()
                fetch.call_args.args[3](b"archive", "")
                self.assertEqual(review.call_args.kwargs["batch"], batch)

    def download(self, handler):
        from PySide6.QtNetwork import QNetworkRequest
        with patch.object(self.maintenance.theme, "packages"), \
             patch.object(self.maintenance.data, "installed", return_value=()):
            self.dialog = self.maintenance.Updates(self.manager)
        # Qt can serve a data URL from memory. Supply only the missing HTTP status.
        self.dialog.start("data:application/octet-stream,archive", 7, handler)
        reply = self.dialog.reply
        reply.setAttribute(QNetworkRequest.HttpStatusCodeAttribute, 200)
        return reply

    def test_modal_review_runs_after_network_cleanup(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QDialog
        events = []

        def review(content):
            events.append(content)
            dialog = QDialog(self.manager)
            QTimer.singleShot(0, dialog.accept)
            dialog.exec()
            self.dialog.accept()

        reply = self.download(review)
        reply.finished.connect(lambda: events.append("finished"))
        reply.destroyed.connect(lambda: events.append("reply gone"))
        reply.manager().destroyed.connect(lambda: events.append("manager gone"))
        QTimer.singleShot(2000, self.dialog, self.dialog.reject)
        self.assertEqual(self.dialog.exec(), QDialog.Accepted)
        self.assertEqual(events, ["finished", "reply gone", "manager gone", b"archive"])
        self.assertTrue(self.manager.isVisible())

    def test_close_after_reply_disposal_cancels_pending_review(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QDialog
        reviews = []
        reply = self.download(reviews.append)
        reply.manager().destroyed.connect(self.dialog.reject)
        QTimer.singleShot(2000, self.dialog, self.dialog.reject)
        self.assertEqual(self.dialog.exec(), QDialog.Rejected)
        self.app.processEvents()
        self.assertEqual(reviews, [])
        self.assertIsNone(self.dialog.reply)
