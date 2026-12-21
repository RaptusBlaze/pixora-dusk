"""First-run and existing component choices in an isolated, offscreen setup dialog."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


class SetupUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("The optional setup dialog requires PySide6")
        scripts = Path(__file__).resolve().parents[1] / "scripts"
        path = patch.object(sys, "path", [str(scripts), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import pixora_setup
        cls.ui = pixora_setup
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        env = patch.dict(os.environ, QT_QPA_PLATFORM="offscreen", HOME=tmp.name,
                         XDG_CONFIG_HOME=tmp.name + "/config", XDG_CACHE_HOME=tmp.name + "/cache",
                         XDG_DATA_HOME=tmp.name + "/data", XDG_STATE_HOME=tmp.name + "/state",
                         KITTY_CONFIG_DIRECTORY=tmp.name + "/kitty",
                         DBUS_SESSION_BUS_ADDRESS="unix:path=" + tmp.name + "/no-session")
        env.start()
        cls.addClassCleanup(env.stop)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        paths = patch.multiple(self.ui.theme, DATA=Path(tmp.name) / "data", STATE=Path(tmp.name) / "state")
        paths.start()
        self.addCleanup(paths.stop)

    def dialog(self, suggested=None, preview=False):
        parent = self.ui.QWidget()
        self.addCleanup(parent.close)
        parent.preview, parent.english, parent.suggested_components = preview, False, suggested
        dialog = self.ui.Setup(parent)
        self.addCleanup(dialog.close)
        dialog.show()
        self.app.processEvents()
        return dialog

    def test_quick_choices_lead_straight_to_review_and_honor_menu_opt_out(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        dialog = self.dialog()
        self.assertTrue(dialog.desktop.isChecked())
        self.assertEqual(set(dialog.selected()), set(self.ui.DEFAULT_SELECTION))
        self.assertFalse(dialog.components.isVisible())
        QTest.keyClick(dialog.desktop, Qt.Key_Left)
        self.assertEqual(dialog.selected(), ["icons"])
        QTest.keyClick(dialog.only_icons, Qt.Key_Right)
        self.assertTrue(dialog.desktop.isChecked())
        QTest.mouseClick(dialog.only_icons.description, Qt.LeftButton)
        self.assertTrue(dialog.only_icons.isChecked())
        self.assertFalse(dialog.desktop.isChecked())
        dialog.launcher.click()
        dialog.language.setCurrentIndex(1)
        self.assertEqual(dialog.only_icons.accessibleName(), "Icons only")
        dialog.next.click()
        self.assertIs(dialog.pages.currentWidget(), dialog.review_page)
        self.assertEqual(dialog.plan.components, ("icons",))
        self.assertFalse(dialog.plan.launcher)
        dialog.back.click()
        self.assertTrue(dialog.overview.isVisible())
        self.assertTrue(dialog.only_icons.isChecked())
        self.assertFalse(dialog.launcher.isChecked())
        self.assertFalse(self.ui.theme.DATA.exists() or self.ui.theme.STATE.exists())

    def test_customizing_and_collapsing_preserve_individual_components(self):
        with patch.object(self.ui.theme, "packages", side_effect=AssertionError):
            dialog = self.dialog(preview=True)
            dialog.only_icons.click()
            dialog.customize.click()
            self.assertIs(dialog.pages.currentWidget(), dialog.choose)
            self.assertEqual(dialog.selected(), ["icons"])
            dialog.checks["lazyvim"].click()
            dialog.collapse.click()
            self.assertFalse(dialog.desktop.isChecked() or dialog.only_icons.isChecked())
            self.assertIn("3 von", dialog.hint.text())
            dialog.language.setCurrentIndex(1)
            self.assertIn("3 of", dialog.hint.text())
            dialog.customize.click()
            self.assertEqual(set(dialog.selected()), {"icons", "lazyvim", "nvim"})
            dialog.desktop_shortcut.click()
            self.assertEqual(set(dialog.selected()), set(self.ui.DEFAULT_SELECTION))
            dialog.next.click()
            self.assertIsNone(dialog.plan)

    def test_import_opens_individual_selection_even_if_empty(self):
        for suggested in ((), ("icons",), ("kitty", "nvim")):
            with self.subTest(suggested=suggested):
                dialog = self.dialog(suggested)
                self.assertTrue(dialog.components.isVisible())
                self.assertEqual(dialog.components.findChildren(self.ui.QComboBox), [])
                self.assertEqual(set(dialog.selected()), set(suggested))
                self.assertEqual(dialog.next.isEnabled(), bool(suggested))

    def test_saved_installation_can_reset_import_without_choosing_an_action(self):
        choice = self.ui.theme.packages().choice
        choice.parent.mkdir(parents=True)
        choice.write_text('["kitty"]')
        dialog = self.dialog(("nvim",))
        self.assertTrue(dialog.components.isVisible())
        self.assertEqual(dialog.components.findChildren(self.ui.QComboBox), [])
        self.assertFalse(dialog.collapse.isVisible())
        self.assertEqual(dialog.selected(), ["nvim"])
        dialog.reset.click()
        self.assertEqual(dialog.selected(), ["kitty"])
        dialog.next.click()
        self.assertEqual(dialog.plan.mode, "update")

    def test_existing_files_without_saved_selection_are_reviewed_before_replacement(self):
        destination = self.ui.theme.packages().destination(self.ui.COMPONENTS["nvim"][0])
        destination.parent.mkdir(parents=True)
        destination.touch()
        dialog = self.dialog()
        self.assertTrue(dialog.components.isVisible())
        dialog.pick(["nvim"])
        dialog.next.click()
        self.assertEqual(dialog.plan.mode, "update")
        self.assertEqual(dialog.next.text(), "Änderungen übernehmen")
        dialog.language.setCurrentIndex(1)
        self.assertEqual(dialog.next.text(), "Apply changes")
        self.assertEqual(destination.read_bytes(), b"")

    def test_move_options_and_review_do_not_change_files_until_confirmed(self):
        image = Path.home() / "Pixora.AppImage"
        image.write_bytes(b"image")
        image.chmod(0o755)
        with patch.multiple(self.ui.runtime, IMAGE=image, IMAGE_STAT=image.stat()):
            dialog = self.dialog(("nvim",))
            self.assertIn("~/Applications/", dialog.launcher_hint.text())
            dialog.launcher.click()
            self.assertTrue(dialog.folder.isHidden())
            dialog.launcher.click()
            dialog.keep.click()
            self.assertEqual(dialog.image_target, image)
            dialog.next.click()
            self.assertIsNone(dialog.plan.move)
            dialog.back.click()
            target = Path.home() / "Apps"
            target.mkdir()
            with patch.object(self.ui.QFileDialog, "getExistingDirectory", return_value=str(target)):
                dialog.folder.click()
            dialog.next.click()
            self.assertEqual(dialog.plan.move.target, target / image.name)
            self.assertTrue(image.is_file())
            dialog.next.click()
            self.assertEqual(dialog.pages.currentWidget(), dialog.finished_page, dialog.info.text())
            self.assertIn(str(target / image.name), dialog.details.text())
            self.assertFalse(image.exists())

    def test_extracted_app_is_not_moved_when_adding_a_shortcut(self):
        image = Path.home() / "My Applications/Pixora Dusk.AppImage"
        with patch.object(self.ui.runtime, "IMAGE", image):
            dialog = self.dialog(("nvim",))
            self.assertIn(str(image), dialog.launcher_hint.text())
            self.assertIn("nicht verschieben", dialog.launcher_hint.text())
            dialog.launcher.click()
            dialog.language.setCurrentIndex(1)
            self.assertFalse(dialog.launcher_hint.isVisible())
            dialog.launcher.click()
            self.assertIn("opens this file", dialog.launcher_hint.text())
            dialog.next.click()
            dialog.show_finish()
            self.assertIn(str(image), dialog.details.text())
            dialog.language.setCurrentIndex(0)
            self.assertIn("nicht verschieben", dialog.details.text())

    def test_existing_foreign_menu_is_left_alone(self):
        path = self.ui.theme.DATA / self.ui.LAUNCHER
        path.parent.mkdir(parents=True)
        path.write_text("custom")
        with patch.object(self.ui.runtime, "IMAGE", Path.home() / "Pixora.AppImage"):
            dialog = self.dialog(("nvim",))
            self.assertFalse(dialog.launcher.isVisible())
            self.assertIn("bleibt unverändert", dialog.launcher_hint.text())
            dialog.next.click()
            self.assertFalse(dialog.plan.launcher)
            self.assertFalse(dialog.plan.errors)
            dialog.next.click()
            self.assertEqual(path.read_text(), "custom")
            self.assertNotIn("Anwendungsmenü", dialog.details.text())

    def test_existing_matching_menu_is_not_offered_again(self):
        self.ui.theme.packages().install_launcher()
        dialog = self.dialog(("nvim",))
        self.assertFalse(dialog.launcher.isVisible())
        self.assertTrue(dialog.launcher_hint.isVisible())
        dialog.next.click()
        self.assertFalse(dialog.plan.launcher)

    def test_long_appimage_path_keeps_the_dialog_compact(self):
        path = Path.home() / ("a" * 200) / "Pixora.AppImage"
        with patch.object(self.ui.runtime, "IMAGE", path):
            dialog = self.dialog(("nvim",))
            self.assertLessEqual(dialog.width(), 820)
            self.assertIn(path.name, dialog.launcher_hint.text())
            self.assertEqual(dialog.launcher_hint.toolTip(), str(path))
