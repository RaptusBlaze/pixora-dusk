"""Diagnostic scans and reviewed repairs operate on temporary XDG trees only."""
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class DiagnosticsTest(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.data, self.state, self.cache = (self.tmp / d for d in ("data", "state", "cache"))
        self.cache.mkdir()
        stack.enter_context(patch.dict(os.environ, HOME=str(self.tmp), XDG_DATA_HOME=str(self.data),
                                       XDG_DATA_DIRS=str(self.tmp / "system"), XDG_CACHE_HOME=str(self.cache),
                                       XDG_CONFIG_HOME=str(self.tmp / "config"), XDG_STATE_HOME=str(self.state),
                                       QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"))
        stack.enter_context(patch.object(sys, "path", [str(SCRIPTS), *sys.path]))
        try:
            import pixora_diagnostics as diag
        except ModuleNotFoundError as exc:
            if exc.name.startswith("PySide6"):
                self.skipTest("PySide6 is optional")
            raise
        self.diag = diag
        stack.enter_context(patch.multiple(diag.theme, STATE=self.state, DATA=self.data))
        stack.enter_context(patch.object(diag.shutil, "which", side_effect=lambda name: "/usr/bin/" + name))
        stack.enter_context(patch.object(diag.browser, "catalog", return_value=[]))
        self.refresh = stack.enter_context(patch.object(diag.browser, "refresh_cache", return_value=True))
        self.qt = diag.QApplication.instance() or diag.QApplication([])
        from PySide6.QtWidgets import QWidget
        self.parent = QWidget()
        self.parent.english, self.parent.preview = True, False
        self.parent.forms, self.parent.select, self.parent.show_status = Mock(), Mock(), Mock()
        self.parent.translate = str
        self.addCleanup(self.parent.close)

    def dialog(self):
        dialog = self.diag.Diagnostics(self.parent)
        dialog.show()
        self.qt.processEvents()
        self.addCleanup(dialog.close)
        return dialog

    def install(self):
        packages = self.diag.theme.packages()
        packages.install(packages.install_plan(components=("konsole",)), selection=("konsole",))
        return packages

    def test_digest_missing_and_reviewed_repair_with_backup_and_rescan(self):
        import pixora_maintenance as maintenance
        packages = self.install()
        profile = packages.destination("konsole/PixoraDusk.profile")
        colors = packages.destination("konsole/PixoraDusk.colorscheme")
        original = profile.read_bytes()
        profile.write_bytes(b"edited")
        colors.unlink()
        dialog = self.dialog()
        dialog.search.setText("PixoraDusk.profile")
        self.assertEqual(dialog.current().state, "modified")
        self.assertIn("Recorded", dialog.current().detail)
        self.assertEqual(dialog.current().action, "repair")
        self.assertTrue(any(f.state == "missing" and f.target == "konsole" for f in dialog.findings))
        review = Mock(return_value=False)
        with patch.object(maintenance.Review, "exec", lambda window: review(window.plan)):
            dialog.action.click()
            plan = review.call_args.args[0]
            self.assertEqual({i.path: i.action for i in plan.files}, {profile: "replace", colors: "add"})
            self.assertEqual(profile.read_bytes(), b"edited")
            self.assertFalse(colors.exists())
            self.assertFalse(list(self.data.glob("pixora-backup-*")))
            review.return_value = True
            dialog.action.click()
        self.assertEqual(profile.read_bytes(), original)
        self.assertTrue(colors.exists())
        backup, = self.data.glob("pixora-backup-*")
        self.assertEqual((backup / "konsole/PixoraDusk.profile").read_bytes(), b"edited")
        self.assertEqual(dialog.current().state, "ok")
        self.assertFalse(dialog.action.isVisible())
        self.refresh.assert_not_called()

    def test_unmanaged_overlays_broken_links_and_icon_caches_are_advisory(self):
        root = self.data / "icons/pixora-dark"
        folder = root / "scalable/apps"
        folder.mkdir(parents=True)
        for cache in (root / "icon-theme.cache", self.cache / "icon-cache.kcache"):
            cache.write_text("unchanged")
            os.utime(cache, (1, 1))
        (folder / "test.svg").write_text("newer icon")
        (folder / "missing.svg").symlink_to("absent")
        findings = list(self.diag.scan())
        links, = [f for f in findings if f.state == "broken"]
        self.assertIn("missing.svg", links.detail)
        self.assertFalse(links.action)
        self.assertTrue(any("test.svg" in f.detail and f.state == "overlay" for f in findings))
        stale = [f for f in findings if f.state == "stale"]
        self.assertEqual(len(stale), 2)
        self.assertFalse(any(f.action for f in stale))
        self.assertEqual((self.cache / "icon-cache.kcache").read_text(), "unchanged")
        self.assertFalse(self.state.exists())
        self.refresh.assert_not_called()

    def test_managed_theme_differentiates_edits_and_missing_files(self):
        packages = self.diag.theme.packages()
        source = self.tmp / "pixora"
        source.mkdir()
        for name in ("index.theme", "changed.svg", "missing.svg", "original.svg"):
            (source / name).write_text(name)
        dest = packages.destination("icons/pixora")
        shutil.copytree(source, dest)
        packages.record_created("icons/pixora")
        (dest / "missing.svg").unlink()
        (dest / "changed.svg").write_text("modified")
        with patch.object(self.diag.theme, "packages", return_value=packages), \
             patch.object(packages, "asset", return_value=source):
            findings = list(self.diag.scan(True))
        modified, = [f for f in findings if f.state == "modified"]
        self.assertIn("missing.svg", modified.detail)
        self.assertIn("changed.svg", modified.detail)
        self.assertNotIn("original.svg", modified.detail)
        self.assertEqual(modified.action, "repair")
        overlay, = [f for f in findings if f.state == "overlay"]
        self.assertIn("changed.svg", overlay.detail)
        self.assertNotIn("missing.svg", overlay.detail)

    def test_malformed_receipt_and_missing_tools_do_not_authorize_repairs(self):
        packages = self.install()
        packages.receipt.write_text("broken")
        with patch.object(self.diag.shutil, "which", return_value=None):
            rows = list(self.diag.scan())
        self.assertTrue(any(f.state == "unreadable" for f in rows))
        self.assertFalse(any(f.action for f in rows))
        self.assertTrue(any(f.title == "kbuildsycoca6" and f.state == "optional" for f in rows))
        self.assertEqual(packages.receipt.read_text(), "broken")

    def test_unavailable_runtime_is_listed_only_once(self):
        self.install()
        with patch.object(self.diag.shutil, "which", return_value=None):
            rows = list(self.diag.scan())
        self.assertEqual([f.state for f in rows if f.title == "kreadconfig6"], ["missing"])
        self.assertTrue(any(f.title == "konsole" and f.state == "missing" for f in rows))

    def test_launcher_shortcut_and_application_cache_confirmation(self):
        from pixora_browser import Browser
        directory = self.tmp / "system/applications"
        directory.mkdir(parents=True)
        for name, icon in (("app", "/opt/icon.svg"), ("another", "unmatched")):
            (directory / (name + ".desktop")).write_text(
                f"[Desktop Entry]\nType=Application\nName={name}\nIcon={icon}\nExec=/never/run\n")
        db = self.cache / "ksycoca6_en_test"
        db.touch()
        os.utime(db, (1, 1))
        dialog = self.dialog()
        dialog.search.setText("/opt/icon.svg")
        self.assertEqual(dialog.current().state, "absolute")
        self.assertTrue(any(f.state == "unmatched" for f in dialog.findings))
        opened = Mock(return_value=0)
        with patch.object(Browser, "exec", lambda window: opened(window.current_app().id)):
            dialog.action.click()
            opened.assert_called_once_with("app.desktop")
        dialog.search.setText("ksycoca6_en_test")
        self.assertEqual(dialog.current().state, "stale")
        prompt = self.diag.QMessageBox
        with patch.object(prompt, "exec", return_value=prompt.Cancel) as confirm:
            dialog.action.click()
            self.refresh.assert_not_called()
            confirm.return_value = prompt.Ok
            dialog.action.click()
            self.refresh.assert_called_once_with()

    def test_preview_stays_read_only_in_german(self):
        packages = self.install()
        path = packages.destination("konsole/PixoraDusk.profile")
        path.unlink()
        self.parent.preview = True
        self.parent.english = False
        dialog = self.dialog()
        self.assertEqual(dialog.windowTitle(), "Systemprüfung")
        self.assertEqual(dialog.current().action, "repair")
        self.assertFalse(dialog.action.isEnabled())
        dialog.run_action()
        self.assertFalse(path.exists())
        dialog.search.setText("no match for this string")
        self.assertIsNone(dialog.current())
        self.assertEqual(dialog.detail.toPlainText(), "Keine Treffer")
        self.refresh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
