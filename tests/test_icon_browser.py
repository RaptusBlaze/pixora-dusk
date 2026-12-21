"""Use small XDG trees. Never talk to a live Plasma session or submit issues."""
from contextlib import ExitStack
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import pixora_browser_data as data

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><rect width="8" height="8" fill="red"/></svg>'
APP = """# Keep this comment
[Desktop Entry]
Type=Application
Name=Paint
Name[de]=Malen
Icon=paint
Icon[de]=org.paint
StartupWMClass=Painter
Exec=/bin/never-run-me %F
Actions=New;

[Desktop Action New]
Name=New
Icon=add
Exec=/bin/never-run-me --new
"""


class Fixture(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.home = self.tmp / "home"
        self.data = self.home / "data"
        self.system = self.tmp / "system"
        self.gallery = self.tmp / "checkout/pixora/scalable"
        stack.enter_context(patch.dict(os.environ, HOME=str(self.home), LANGUAGE="de_DE:en",
                                       XDG_DATA_DIRS=str(self.system), XDG_DATA_HOME=str(self.data),
                                       XDG_CONFIG_HOME=str(self.home / "config"), XDG_CACHE_HOME=str(self.home / "cache"),
                                       QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software"))
        stack.enter_context(patch.multiple(data.theme, ROOT=self.tmp / "checkout",
                                           DATA=self.data, STATE=self.home / "state"))
        self.local = self.data / "applications/paint.desktop"
        self.app = self.system / "applications/paint.desktop"
        for folder in (self.local.parent, self.app.parent, self.gallery / "apps", self.gallery / "mimetypes"):
            folder.mkdir(parents=True)
        self.app.write_text(APP)
        (self.gallery / "apps/paint.svg").write_text(SVG)
        (self.gallery / "apps/org.paint.svg").symlink_to("paint.svg")
        (self.gallery / "mimetypes/application-pdf.svg").write_text(SVG.replace("red", "blue"))

    def change(self, choice="mimetypes/application-pdf"):
        plan = data.plan_assignments({"paint.desktop": choice})
        data.apply_assignments(plan)


class LauncherTest(Fixture):
    def test_inventory_uses_xdg_precedence_and_real_aliases(self):
        (self.gallery / "apps/leak.svg").symlink_to(self.app)
        (self.gallery / "apps/broken.svg").symlink_to("absent.svg")
        self.assertEqual(len(data.catalog()), 2)
        for index, flags in enumerate(("Hidden=true", "NoDisplay=true", "OnlyShowIn=GNOME;",
                                       "NotShowIn=KDE;", "TryExec=/no/command")):
            (self.app.parent / f"{index}.desktop").write_text(APP.replace("Actions=New;", flags))
        app, = data.applications()
        self.assertEqual((app.name, app.icon, app.artwork, app.status), ("Malen", "org.paint", "apps/paint", "covered"))
        self.local.write_text("[Desktop Entry]\nHidden=true\n")
        self.assertEqual(data.applications(), [])

    def test_absolute_icon_is_distinct_from_missing_and_draft_omits_paths(self):
        self.local.write_text(APP.replace("org.paint", "/home/user/private/pic.svg"))
        app, = data.applications()
        self.assertEqual(app.status, "absolute")
        draft, url = data.report(app)
        self.assertNotIn("/home", draft)
        self.assertIn("Icon=pic.svg", draft)
        self.assertIn("StartupWMClass=Painter", draft)
        self.assertEqual(parse_qs(urlsplit(url).query)["body"], [draft])
        self.local.write_text(APP.replace("org.paint", "unmatched"))
        self.assertEqual(data.applications()[0].status, "missing")

    def test_bad_launcher_filename_does_not_break_other_assignments(self):
        (self.app.parent / os.fsdecode(b"bad-\xff.desktop")).write_text(APP)
        self.change()
        self.assertEqual(data.assignments(), {"paint.desktop": "mimetypes/application-pdf"})

    def test_only_selected_launcher_is_overridden_and_can_be_reset(self):
        (self.app.parent / "other.desktop").write_text(APP)
        self.change()
        self.assertEqual(data.assignments(), {"paint.desktop": "mimetypes/application-pdf"})
        self.assertEqual(data.plan_assignments(data.assignments()), ())
        self.assertEqual(self.app.read_text(), APP)
        self.assertFalse((self.local.parent / "other.desktop").exists())
        self.assertIn("Icon=add\nExec=/bin/never-run-me --new", self.local.read_text())
        image, record = data._paths("paint.desktop")
        self.assertIn("Icon[de]=" + str(image), self.local.read_text())
        self.assertEqual(image.read_text(), SVG.replace("red", "blue"))
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.change("apps/paint")
        self.assertEqual(image.read_text(), SVG)
        (self.gallery / "apps/paint.svg").unlink()
        self.change(None)
        self.assertFalse(any(path.exists() for path in (self.local, image, record)))
        self.assertEqual(data.assignments(), {})

    def test_local_file_without_icon_survives_multiple_changes_byte_for_byte(self):
        raw = APP.replace("Icon=paint\n", "").replace("\n", "\r\n").encode()
        self.local.write_bytes(raw)
        self.local.chmod(0o750)
        self.change()
        self.assertIn(b"\r\nIcon=/", self.local.read_bytes())
        self.change("apps/paint")
        self.change(None)
        self.assertEqual(self.local.read_bytes(), raw)
        self.assertEqual(self.local.stat().st_mode & 0o777, 0o750)

    def test_review_expires_and_conflicts_are_protected(self):
        plan = data.plan_assignments({"paint.desktop": "apps/paint"})
        self.app.write_text(APP + "# edited after review\n")
        with self.assertRaises(RuntimeError):
            data.apply_assignments(plan)
        self.assertFalse(self.local.exists())
        self.change()
        edited = self.local.read_text() + "# user change\n"
        self.local.write_text(edited)
        self.assertEqual(data.applications()[0].status, "changed")
        for choice in ("apps/paint", None):
            with self.assertRaises(ValueError):
                self.change(choice)
        self.assertEqual(self.local.read_text(), edited)

    def test_rejects_redirects_unknown_desktop_ids_and_icon_paths(self):
        for mapping in ({"../paint.desktop": "apps/paint"}, {"paint.desktop": str(self.app)}):
            with self.assertRaises(ValueError):
                data.plan_assignments(mapping)
        self.local.symlink_to(self.app)
        with self.assertRaises(ValueError):
            self.change()
        self.local.unlink()
        (self.data / "pixora").symlink_to(self.system)
        with self.assertRaises(ValueError):
            self.change()
        self.assertEqual(self.app.read_text(), APP)

    def test_batch_is_rolled_back_if_another_launcher_cannot_be_written(self):
        (self.app.parent / "second.desktop").write_text(APP)
        plan = data.plan_assignments({"paint.desktop": "apps/paint", "second.desktop": "apps/paint"})
        write = data._write

        def fail_second(path, old, new):
            if path.name == "second.desktop":
                raise OSError("test failure")
            write(path, old, new)

        with patch.object(data, "_write", side_effect=fail_second), self.assertRaises(OSError):
            data.apply_assignments(plan)
        for change in plan:
            self.assertFalse(any(edit.path.exists() for edit in change.edits))


class BrowserTest(Fixture):
    def browser(self, preview=False, selected=None):
        try:
            with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
                import pixora_browser as ui
        except ModuleNotFoundError as exc:
            if exc.name.startswith("PySide6"):
                self.skipTest("PySide6 is optional")
            raise
        self.ui = ui
        self.qt = ui.QApplication.instance() or ui.QApplication([])
        self.window = ui.QWidget()
        self.window.english, self.window.preview = True, preview
        self.addCleanup(self.window.close)
        dialog = ui.Browser(self.window, selected)
        dialog.show()
        self.qt.processEvents()
        self.addCleanup(dialog.close)
        return dialog

    def test_alias_mime_type_and_exports(self):
        dialog = self.browser()
        dialog.search.setText("org.paint")
        self.assertEqual(dialog.grid.count(), 1)
        dialog.copy.click()
        self.assertEqual(self.qt.clipboard().text(), "org.paint")
        dialog.search.setText("application/pdf")
        dialog.sizes.setCurrentText("128 px")
        self.assertEqual(dialog.selected.id, "mimetypes/application-pdf")
        self.assertEqual([sample.pixmap().width() for sample in dialog.samples], [128, 128])
        for button, suffix in zip(dialog.exports, ("svg", "png")):
            with patch.object(self.ui.QFileDialog, "getSaveFileName", return_value=(str(self.tmp / "out"), "")):
                button.click()
            self.assertTrue((self.tmp / f"out.{suffix}").is_file())
        self.assertEqual((self.tmp / "out.svg").read_text(), SVG.replace("red", "blue"))
        image = self.ui.QPixmap(str(self.tmp / "out.png")).toImage()
        self.assertEqual(image.width(), 128)
        self.assertEqual(image.pixelColor(10, 10).blue(), 255)
        self.assertEqual(image.pixelColor(127, 127).alpha(), 0)
        with self.assertRaises(ValueError):
            self.ui.export_icon(dialog.selected, self.gallery / "apps/paint.svg", 16)

    def test_restore_when_update_moves_executable_and_local_launcher_masks_it(self):
        program = self.tmp / "paint"
        program.touch(mode=0o700)
        self.app.write_text(APP.replace("Actions=New;", f"TryExec={program}\nActions=New;"))
        self.change()
        program.unlink()
        self.app.write_text(APP)
        dialog = self.browser(selected="paint.desktop")
        self.assertFalse(dialog.current_app().available)
        self.assertFalse(dialog.choose.isEnabled())
        self.assertTrue(dialog.restore.isEnabled())
        self.assertEqual(data.assignments(), {})
        with self.assertRaises(ValueError):
            self.change("apps/paint")
        with patch.object(data, "refresh_cache", return_value=True), \
             patch.object(dialog, "confirm", return_value=True):
            dialog.restore.click()
        self.assertFalse(self.local.exists())
        self.assertTrue(dialog.current_app().available)
        self.assertEqual(dialog.current_app().path, self.app)

    def test_app_and_icon_first_flows_and_explicit_report(self):
        dialog = self.browser(selected="paint.desktop")
        self.assertEqual(dialog.tabs.currentIndex(), 1)
        dialog.choose.click()
        self.assertEqual(dialog.selected.id, "apps/paint")
        dialog.search.setText("pdf")
        with patch.object(data, "refresh_cache", return_value=True) as refresh, \
             patch.object(dialog, "confirm", return_value=False) as confirm, \
             patch.object(self.ui.QDesktopServices, "openUrl", return_value=True) as external:
            dialog.assign.click()
            self.assertFalse(self.local.exists())
            confirm.return_value = True
            dialog.assign.click()
            self.assertTrue(dialog.restore.isEnabled())
            self.assertEqual(data.assignments(), {"paint.desktop": "mimetypes/application-pdf"})
            dialog.restore.click()
            self.assertFalse(self.local.exists())
            dialog.tabs.setCurrentIndex(0)
            dialog.pick.click()
            dialog.use_pinned.click()
            self.assertTrue(self.local.exists())
            dialog.restore.click()
            self.assertEqual(refresh.call_count, 4)
            confirm.return_value = False
            dialog.request.click()
            external.assert_not_called()
            confirm.return_value = True
            dialog.request.click()
            external.assert_called_once()

    def test_preview_and_empty_results(self):
        dialog = self.browser(preview=True)
        self.assertFalse(dialog.exports[0].isEnabled())
        dialog.pick.click()
        self.assertFalse(dialog.request.isEnabled())
        self.assertFalse(dialog.use_pinned.isEnabled())
        dialog.query.setText("unknown app")
        self.assertIsNone(dialog.current_app())
        dialog.search.setText("unknown icon")
        self.assertIsNone(dialog.selected)
        self.assertFalse(dialog.pick.isEnabled())


if __name__ == "__main__":
    unittest.main()
